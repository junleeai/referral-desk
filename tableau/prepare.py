"""Prepare local, separate Tableau inputs from a completed Milestone 5 verification."""

import argparse
import csv
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, stdev
from tempfile import mkdtemp

if __package__:
    from .acceptance import verify
else:
    from acceptance import verify

ROOT = Path(__file__).resolve().parents[1]
FLAGS = "pending scheduled completed cancelled overdue today flagged documents missing_id missing_code duplicates".split()
COLUMNS = "referral_id clinic specialty created_date check_date status age_days age_band due_date pending overdue today flagged documents missing_id missing_code duplicates".split()
HEADERS = "Referral ID|Clinic|Specialty|Created Date|Check Date|Status|Age Days|Age Band|Due Date|Pending Flag|Overdue Flag|Today Flag|Quality Flag|Missing Docs|Missing ID|Missing Code|Duplicate Flag".split(
    "|"
)
ARMS = {"Basic": "Basic Excel", "Enhanced": "Enhanced Excel", "Central": "ReferralDesk"}
CASES = "Reference Low Moderate High Volume Delayed Concurrent Outage Limited Offline NoSkip NoTypo".split()
RATES = {
    "status_rate": ("correct", "records"),
    "miss_rate": ("missed", "due"),
    "reconciliation": ("matched", "records"),
    "uninspected_rate": ("uninspected", "due"),
}
STUDY = "Scenario|Seed|Workflow|Batch Size|Correct Status|Matched Records|True Due|Missed Due|Uninspected Due|Inspection Slots|Status Gap|Miss Gap|Reconciliation Gap|Inspection Gap".split(
    "|"
)


def check(valid, context):
    if not valid:
        raise ValueError(context)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, headers, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        check(next(reader) == headers, path)
        for actual, values in zip(reader, rows, strict=True):
            check(actual == list(map(str, values)), path)
    return f"{path.name}  {len(rows):,} rows  SHA256 {sha256(path.read_bytes()).hexdigest()}"


def benchmark(folder):
    raw = read(folder / "operations.csv")
    check(
        len(raw) == 50000 and len({r["referral_id"] for r in raw}) == 50000,
        "Expected unique 50K baseline",
    )
    by = {
        "executive": "check_date",
        "clinic": "clinic",
        "specialty": "specialty",
        "aging": "age_band",
        "creation": "created_date",
    }
    totals = {k: defaultdict(lambda: [0] * (len(FLAGS) + 2)) for k in by}
    result = []
    for r in raw:
        ref = r["referral_id"]
        age = (date(2026, 10, 11) - date.fromisoformat(r["created_date"])).days
        band = (
            "0–6" if age < 7 else "7–13" if age < 14 else "14–29" if age < 30 else "30+"
        )
        check(
            ref
            and r["check_date"] == "2026-10-11"
            and r["contacts"] == "0"
            and age >= 0
            and int(r["age_days"]) == age
            and r["age_band"] == band,
            ref,
        )
        flags = [int(r[k]) for k in FLAGS]
        check(
            set(flags) <= {0, 1}
            and flags[:4] == [int(r["status"].lower() == k) for k in FLAGS[:4]]
            and sum(flags[:4]) == 1,
            ref,
        )
        check(
            flags[6] == max(flags[7:])
            and r["clinic"] in {"Clinic " + c for c in "ABCD"}
            and r["specialty"],
            ref,
        )
        due = (
            str(date.fromisoformat(r["created_date"]) + timedelta(days=7))
            if flags[0]
            else ""
        )
        check(
            due == r["due_date"]
            and flags[4:6]
            == [int(bool(due) and due < r["check_date"]), int(due == r["check_date"])],
            ref,
        )
        values = [1, *flags, flags[0] * age]
        for name, key in by.items():
            bucket = totals[name][r[key]]
            for i, v in enumerate(values):
                bucket[i] += v
        result.append([r[k] for k in COLUMNS])
    for name, key in by.items():
        control = read(folder / (name + ".csv"))
        check(
            len(control) == len(totals[name])
            and {r[key] for r in control} == set(totals[name]),
            name,
        )
        for r in control:
            check(
                totals[name][r[key]]
                == [int(r[k]) for k in ["total", *FLAGS, "pending_days"]],
                (name, r[key]),
            )
    check(
        totals["executive"]["2026-10-11"]
        == [
            50000,
            22624,
            12402,
            12468,
            2506,
            16913,
            706,
            9292,
            5479,
            686,
            2521,
            1174,
            416481,
        ],
        "Baseline KPI mismatch",
    )
    return result


def experiment(folder):
    raw = read(folder / "runs.csv")
    records = {(r["scenario"], int(r["seed"]), r["workflow"]): r for r in raw}
    expected = {(c, i, a) for c in CASES for i in range(5100, 5130) for a in ARMS}
    check(
        len(raw) == len(expected) and set(records) == expected,
        "Scenario/seed/workflow coverage",
    )
    summary = {
        (r["scenario"], r["workflow"], r["metric"], r["contrast"]): r
        for r in read(folder / "summary.csv")
    }
    values = defaultdict(list)
    result = []
    for c, i, a in sorted(records):
        r = records[c, i, a]
        base = records[c, i, "Enhanced"]
        check(
            all(r[k] == base[k] for k in ("input_sha256", "due", "records"))
            and r["input_sha256"],
            "Unpaired batch",
        )
        n, correct, matched, due, missed, left = (
            int(r[k]) for k in "records correct matched due missed uninspected".split()
        )
        check(
            n == (480 if c == "Volume" else 240)
            and 0 <= matched <= correct <= n
            and 0 <= missed <= left <= due <= n
            and due > 0,
            "Invalid counts",
        )
        gaps = []
        for metric, (num, den) in RATES.items():
            rate = int(r[num]) / int(r[den])
            check(isclose(rate, float(r[metric]), abs_tol=1e-12), metric)
            values[c, a, metric, "level"].append(rate)
            if a == "Central":
                diff = rate - int(base[num]) / int(base[den])
                values[c, "Enhanced", metric, "Central minus comparator"].append(diff)
                gaps.append(diff)
        result.append(
            [
                c,
                i,
                ARMS[a],
                n,
                correct,
                matched,
                due,
                missed,
                left,
                15 if c == "Limited" else 60,
                *(gaps or [""] * 4),
            ]
        )
    for key, sample in values.items():
        ctrl = summary[key]
        m = mean(sample)
        half = 2.04523 * stdev(sample) / sqrt(30)
        check(
            len(sample) == int(ctrl["n"]) == 30
            and all(
                isclose(v, float(ctrl[k]), abs_tol=1e-12)
                for k, v in [("mean", m), ("lower", m - half), ("upper", m + half)]
            ),
            key,
        )
    return result


def prepare(bi, study):
    data = benchmark(bi / "baseline")
    runs = experiment(study)
    (ROOT / "generated").mkdir(exist_ok=True)
    out = Path(mkdtemp(prefix="tableau-", dir=ROOT / "generated"))
    checks = [
        write(out / "ReferralSnapshot.csv", HEADERS, data),
        write(out / "WorkflowRuns.csv", STUDY, runs),
    ]
    verify(out / "ReferralSnapshot.csv")
    checks += [
        "PASS  Clinic acceptance tables, pooled totals and filtered cohorts",
        "PASS  Five dbt rollups and benchmark controls",
        "PASS  All scenario, seed and workflow keys paired",
        "PASS  144 level and 48 paired mean and interval comparisons",
    ]
    (out / "validation.txt").write_text("\n".join(checks) + "\n")
    print(*checks, out, sep="\n")
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--bi", type=Path, required=True)
    cli.add_argument("--study", type=Path, required=True)
    args = cli.parse_args()
    prepare(args.bi, args.study)
