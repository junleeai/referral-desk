"""Measure the unchanged worklist on initial referrals and exercise versioned imports."""
import argparse
from collections import defaultdict
from contextlib import closing
from datetime import date, timedelta
from itertools import combinations
import json
from pathlib import Path
import platform
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

from benchmark_files import hashes, json_text, run_folder
from pipeline import AS_OF, CLINICS, FIELDS, connect, log_contact, queue, run, sync


RULE_ORDER = ("Duplicate pairs", "Same-day pairs", "Shifted pairs", "Duplicate rows",
              "Missing patient ID", "Missing code", "Missing documents", "Any issue (rows)")


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} mismatch: got {actual!r}, expected {expected!r}")


def ratio(count, total):
    return count / total if total else None


def score(predicted, truth):
    hits = len(predicted & truth)
    return dict(tp=hits, fp=len(predicted - truth), fn=len(truth - predicted),
                predicted=len(predicted), actual=len(truth),
                precision=ratio(hits, len(predicted)), recall=ratio(hits, len(truth)))


def predicted_pairs(rows):
    # The SQL view supplies flags, not pair IDs. Expand only within its exact partition.
    groups = defaultdict(list)
    for row in rows:
        if row["possible_duplicate"] and row["patient_id"]:
            key = (row["patient_id"], row["clinic_id"], row["specialty"], row["created_date"])
            groups[key].append(row["referral_id"])
    return {pair for group in groups.values() for pair in combinations(sorted(group), 2)}


def workload(rows):
    pending = sum(r["status"] == "Pending" for r in rows)
    due = sum(r["due"] for r in rows)
    return dict(rows=len(rows), pending=pending, due=due,
                pending_share=ratio(pending, len(rows)), due_share=ratio(due, pending),
                review=sum(bool(r["issues"]) for r in rows))


def measure(rows, truth):
    dates = {r["referral_id"]: r["created_date"] for r in rows}
    pairs = {k: {tuple(sorted(pair)) for pair in v} for k, v in truth["pairs"].items()}
    actual = pairs["same_day"] | pairs["shifted"]
    predicted = predicted_pairs(rows)
    same_day = {(a, b) for a, b in predicted if dates[a] == dates[b]}
    rules = {
        "Duplicate pairs": score(predicted, actual),
        "Same-day pairs": score(same_day, pairs["same_day"]),
        "Shifted pairs": score(predicted - same_day, pairs["shifted"]),
    }
    flagged = {r["referral_id"] for r in rows if r["possible_duplicate"]}
    check(len(flagged.symmetric_difference({ref for p in predicted for ref in p})), 0,
          "Unpaired SQL flags")
    duplicate_rows = {ref for pair in actual for ref in pair}
    rules["Duplicate rows"] = score(flagged, duplicate_rows)
    needs_review = duplicate_rows.copy()
    for key, label in (("patient_id", "Missing patient ID"), ("code", "Missing code"),
                       ("documents", "Missing documents")):
        found = {r["referral_id"] for r in rows if label in r["issues"].split(" / ")}
        expected = set(truth["missing"][key])
        needs_review.update(expected)
        rules[label] = score(found, expected)
    rules["Any issue (rows)"] = score({r["referral_id"] for r in rows if r["issues"]}, needs_review)
    clinics = {c: workload([r for r in rows if r["clinic_id"] == c]) for c in CLINICS}
    controls = {k: {"total": len(pairs[k]), "flagged": len(predicted & pairs[k])}
                for k in ("lookalike", "different_specialty")}
    return dict(rules=rules, clinics=clinics, total=workload(rows), controls=controls,
                examples={"false_positives": sorted(predicted-actual)[:3],
                          "false_negatives": sorted(actual-predicted)[:3]})


def exercise(db, folder, manifest, truth, day, timings):
    expected = manifest["expected"]
    results = {}

    def actions():
        return db.execute("SELECT * FROM actions ORDER BY action_id").fetchall()

    def state():
        return (db.execute("SELECT * FROM referrals ORDER BY referral_id").fetchall(),
                db.execute("SELECT * FROM source_history ORDER BY referral_id, updated_at_utc").fetchall(),
                actions())

    def replay_marker():
        # SQLite counts writes directly. Compare complete logical state on PostgreSQL.
        return db.total_changes if isinstance(db, sqlite3.Connection) else state()

    def ingest(name, filename):
        replay = name.endswith("_replay")
        if replay:
            marker = replay_marker()
        start = perf_counter()
        results[name] = sync(db, folder / filename)
        timings[name] = round(perf_counter()-start, 4)
        check(results[name], expected[name], name)
        if replay and marker != replay_marker():
            raise ValueError(f"{name} changed the database")

    ingest("initial", "initial.csv")
    ingest("initial_replay", "initial.csv")
    start = perf_counter()
    rows = queue(db, day)
    timings["initial_queue"] = round(perf_counter()-start, 4)
    check(len(rows), manifest["rows"], "Initial rows")
    check(db.execute("SELECT COUNT(*) FROM source_history").fetchone()[0], len(rows), "Initial history")
    snapshot = date.fromisoformat(manifest["config"]["snapshot"])
    boundary = truth["boundary_age_days"]
    observed = {}
    for row in rows:
        ref = row["referral_id"]
        if ref in boundary:
            due = snapshot + timedelta(days=7-boundary[ref])
            check((row["due_date"], row["due"]), (str(due), due <= day), "Seven-day rule")
            observed[str(boundary[ref])] = row["due"]
    check(sorted(observed), ["6", "7", "8"], "Boundary ages")
    metrics = measure(rows, truth)
    del rows

    action = manifest["action"]
    target = action["referral_id"]
    log_contact(db, target, action["actor"], action["note"], date.fromisoformat(action["next_contact"]))

    before = actions()
    check(len(before), expected["staff_actions"], "Staff count")
    check(before[0][1:5], (target, action["actor"], action["note"], action["next_contact"]), "Action")
    ingest("updates", "updates.csv")
    ingest("updates_replay", "updates.csv")
    check(actions(), before, "Staff history after correction and replay")
    versions = run(db, "SELECT snapshot FROM source_history WHERE referral_id=? ORDER BY updated_at_utc",
                   (target,)).fetchall()
    docs = FIELDS.index("documents_complete")
    check([json.loads(r[0])[docs] for r in versions], ["no", "yes"], "Document correction")
    corrected = run(db, "SELECT documents_complete, note, next_contact FROM worklist WHERE referral_id=?",
                    (target,)).fetchone()
    check(corrected, ("yes", action["note"], action["next_contact"]), "Corrected worklist")

    # Compare both source tables and staff history across the mid-batch failure.
    prior = state()
    try:
        sync(db, folder / "malformed.csv")
    except ValueError as exc:
        if not str(exc).startswith("Row 3:"):
            raise
    else:
        raise ValueError("Malformed batch accepted")
    if state() != prior:
        raise ValueError("Malformed batch changed database contents")
    for key, table in zip(("final_rows", "final_versions", "staff_actions"), prior):
        results[key] = len(table)
        check(results[key], expected[key], key)
    results.update(rollback_verified=True, action_preserved=True, boundary_due_by_age=observed,
                   corrected_id=target)
    return metrics, results


def percent(value):
    return "unavailable" if value is None else f"{value:.2%}"


def report(summary):
    data = summary["initial"]
    syncs = summary["sync"]
    env = summary["environment"]
    lines = [
        "# ReferralDesk · Milestone 1 benchmark", "",
        f"Independent AI-assisted simulation · seed {summary['seed']} · initial snapshot {summary['snapshot']} "
        f"· follow-up check {summary['as_of']}.",
        f"Python {env['python']} on {env['platform']} with SQLite {env['sqlite']} in memory.", "",
        "## Initial worklist", "",
        "| Clinic | Referrals | Pending / referrals | Due / pending | Distinct rows for review |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in [*data["clinics"].items(), ("All", data["total"])]:
        lines.append(f"| {name} | {row['rows']:,} | {row['pending']:,} ({percent(row['pending_share'])}) "
                     f"| {row['due']:,} ({percent(row['due_share'])}) | {row['review']:,} |")
    lines += ["", "## Detection against the separate answer key", "",
              "| Rule | Predicted | Actual | TP | FP | FN | Precision | Recall |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name in RULE_ORDER:
        s = data["rules"][name]
        lines.append(f"| {name} | {s['predicted']:,} | {s['actual']:,} | {s['tp']:,} | {s['fp']:,} "
                     f"| {s['fn']:,} | {percent(s['precision'])} | {percent(s['recall'])} |")
    lines += ["", "TP counts correct flags, FP false alarms and FN misses. Precision divides TP by "
              "predicted and recall divides TP by actual. Zero denominators are unavailable. "
              "Each pair is unordered. The last row counts each referral once, including overlaps.", ""]
    controls = data["controls"]
    lines.append("Legitimate pairs flagged by the duplicate rule were " +
                 " and ".join(f"{controls[k]['flagged']}/{controls[k]['total']} {k.replace('_', ' ')}"
                              for k in ("lookalike", "different_specialty")) + ".")
    for label in ("false_positives", "false_negatives"):
        pairs = data["examples"][label]
        examples = ", ".join(" + ".join(pair) for pair in pairs) or "none"
        lines.append(f"- Example {label.replace('_', ' ')} include {examples}.")
    lines += ["", "The baseline requires a matching nonblank patient, clinic, specialty and day. "
              "A changed day splits a duplicate. Two distinct orders can share every key. "
              "These results describe the injected cases only and do not establish clinical effectiveness.",
              "", "## Import and recovery", "",
              "| Batch | Inserted | Updated | Unchanged | Stale | Seconds |",
              "|---|---:|---:|---:|---:|---:|"]
    for key in ("initial", "initial_replay", "updates", "updates_replay"):
        b = syncs[key]
        lines.append(f"| {key.replace('_', ' ')} | {b['inserted']:,} | {b['updated']} | {b['unchanged']:,} "
                     f"| {b['stale']} | {summary['seconds'][key]:.4f} |")
    lines += ["", f"Final state matched the manifest with {syncs['final_rows']:,} referrals, "
              f"{syncs['final_versions']:,} source versions and {syncs['staff_actions']} staff action. "
              f"The action on {syncs['corrected_id']} survived document correction and replay. "
              "Both replays wrote zero rows. The malformed batch rolled back completely.",
              "", "Pending boundary checks at snapshot ages " +
              ", ".join(f"{age} days ({'due' if due else 'not due'})"
                        for age, due in sorted(syncs["boundary_due_by_age"].items())) + " passed.",
              "", f"Initial worklist took {summary['seconds']['initial_queue']:.4f} s. "
              f"Total evaluation took {summary['seconds']['evaluation']:.4f} s including hash checks, "
              "imports, scoring and recovery checks, excluding generation and report writing.", ""]
    return "\n".join(lines)


def protect_reports(folder):
    summary, markdown = folder / "summary.json", folder / "report.md"
    if not summary.exists() and not markdown.exists():
        return
    try:
        previous = json.loads(summary.read_bytes())
        if (summary.read_bytes() == json_text(previous).encode() and
                markdown.read_bytes() == report(previous).encode()):
            return
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        pass
    raise FileExistsError("Existing report files are incomplete or edited. Choose a new run directory")


def load_inputs(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    check(manifest["format"], 1, "Manifest format")
    check(hashes(folder), manifest["sha256"], "Input SHA-256")
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    counts = manifest["denominators"]
    check(manifest["rows"], counts["rows"], "Row denominator")
    for key, name in (("pairs", "pairs_by_scenario"), ("missing", "missing_by_rule")):
        check({k: len(v) for k, v in truth[key].items()}, counts[name], name)
    return manifest, truth


def evaluate(folder, day=AS_OF):
    start = perf_counter()
    folder = run_folder(folder)
    protect_reports(folder)
    manifest, truth = load_inputs(folder)
    timings = {}
    with closing(connect(":memory:")) as db:
        metrics, results = exercise(db, folder, manifest, truth, day, timings)
    timings["evaluation"] = round(perf_counter()-start, 4)
    summary = dict(seed=manifest["seed"], snapshot=manifest["config"]["snapshot"], as_of=str(day),
                   environment=dict(python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                                    platform=platform.platform()),
                   initial=metrics, sync=results, seconds=timings)
    with TemporaryDirectory(dir=folder) as temp:
        for name, content in (("summary.json", json_text(summary)), ("report.md", report(summary))):
            path = Path(temp) / name
            path.write_text(content, encoding="utf-8", newline="")
            path.replace(folder / name)
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, required=True)
    cli.add_argument("--as-of", type=date.fromisoformat, default=AS_OF)
    args = cli.parse_args()
    try:
        print(report(evaluate(args.input, args.as_of)))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        cli.error(str(exc))
