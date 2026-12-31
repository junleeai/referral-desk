"""Rebuild two isolated synthetic reporting cuts and validate the offline dashboards."""

import argparse
import csv
import json
import os
import statistics
import subprocess
import sys
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import mkdtemp
from time import perf_counter

import operations
import workflow
from pipeline import ROOT, connect, sync
from verify_milestone_2 import scenario, serve, create_app, timed
from verify_postgres import disposable_postgres

PROJECT = ROOT / "analytics"
MARTS = {
    "followups": "action_date outcome contacts contacted_referrals",
    "operations": "referral_id clinic_id specialty status created_date check_date source_time due_date age_days age_band missing_id missing_code documents duplicates flagged overdue today pending scheduled completed cancelled clinic week_start month_start contacts",
    "sync": "run_id state started_time retries deliveries inserted updated unchanged stale rejected",
    "reviews": "kind reviewed_versions resolved",
}
for name, key in zip(
    ("executive", "clinic", "aging", "specialty", "creation"),
    ("check_date", "clinic", "age_band", "specialty", "created_date"),
    strict=True,
):
    MARTS[name] = (
        key
        + " total pending scheduled completed cancelled overdue today flagged documents missing_id missing_code duplicates contacts pending_days"
    )


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def build(base, out, day, docs):
    profile = dict(
        type="postgres",
        host=str(base),
        user="bench",
        dbname="postgres",
        port=5432,
        schema="analytics",
        threads=4,
        sslmode="disable",
    )
    profile["pass"] = ""
    (base / "profiles.yml").write_text(
        json.dumps({"referral_bi": {"target": "demo", "outputs": {"demo": profile}}})
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("DBT_")}
    env.update(
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_VERSION_CHECK="false",
        DBT_PROFILES_DIR=str(base),
        DBT_TARGET_PATH=str(out / "target"),
        DBT_LOG_PATH=str(base / "logs"),
    )

    def dbt(*args):
        subprocess.run(
            [
                ROOT / ".venv/bi/bin/dbt",
                "--quiet",
                *args,
                "--vars",
                json.dumps({"check_date": str(day)}),
            ],
            env=env,
            cwd=PROJECT,
            check=True,
        )

    start = perf_counter()
    dbt("build")
    elapsed = perf_counter() - start
    results = json.loads((out / "target/run_results.json").read_text())["results"]
    models = {
        r["unique_id"].split(".")[-1]: round(r["execution_time"], 4)
        for r in results
        if r["status"] == "success"
    }
    tests = sum(r["status"] == "pass" for r in results)
    require(tests and len(models) + tests == len(results), "dbt results")
    if docs:
        dbt("docs", "generate", "--static")
        for file in ("manifest.json", "catalog.json", "static_index.html"):
            require((out / "target" / file).stat().st_size > 1000, file)
    return dict(build_seconds=round(elapsed, 3), models=models, tests=tests)


def export(db, out):
    start = perf_counter()
    data = {}
    for name, columns in MARTS.items():
        path = out / f"{name}.csv"
        rows = db.execute(
            f"select {','.join(columns.split())} from analytics.mart_{name} order by 1,2"
        ).fetchall()
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(columns.split())
            writer.writerows(rows)
        data[name] = rows
    elapsed = perf_counter() - start
    for name, rows in data.items():
        with (out / f"{name}.csv").open(newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            require(next(reader) == MARTS[name].split(), name)
            for original, row in zip(rows, reader, strict=True):
                require(row == ["" if x is None else str(x) for x in original], name)
    return round(elapsed, 4)


def reconcile(db, oracle, day, baseline):
    totals, clinics = operations.overview(db, day)
    independent = operations.overview(oracle, day)
    if baseline:
        require((totals, clinics) == independent, "SQLite baseline")
        require(
            [
                totals[k]
                for k in "total pending scheduled completed cancelled overdue today flagged documents missing_code missing_id duplicates age0 age1 age2 age3".split()
            ]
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
                2521,
                686,
                1174,
                11054,
                11051,
                17262,
                10633,
            ],
            "M1/M3",
        )
    else:
        for key in (
            "total",
            "pending",
            "scheduled",
            "completed",
            "cancelled",
            "flagged",
        ):
            require(totals[key] == independent[0][key], key)
    for name in ("executive", "clinic"):
        fields = MARTS[name].split()
        for row in db.execute(f"select {','.join(fields)} from analytics.mart_{name}"):
            expected = (
                totals if name == "executive" else clinics[row[0].replace(" ", "_")]
            )
            for k, v in zip(fields[1:-2], row[1:-2], strict=True):
                require(v == expected[k], (name, k, v, expected[k]))
    require(
        db.execute("select sum(contacts) from analytics.mart_operations").fetchone()[0]
        == (0 if baseline else 2),
        "contacts",
    )
    reviews = db.execute(
        "select * from analytics.mart_reviews order by kind"
    ).fetchall()
    require(
        reviews == ([] if baseline else [("event", 1, 0), ("referral", 1, 1)]),
        "resolution",
    )
    return totals


def measure(db):
    result = {}
    for name, sql in {
        "clinic": "select * from analytics.mart_clinic order by clinic",
        "detail": "select clinic,sum(overdue),sum(pending) from analytics.mart_operations group by clinic",
        "filtered": "select specialty,count(*) from analytics.mart_operations where clinic='Clinic D' and pending=1 group by specialty",
    }.items():
        db.execute(sql).fetchall()
        times = []
        for _ in range(20):
            start = perf_counter()
            db.execute(sql).fetchall()
            times.append((perf_counter() - start) * 1000)
        result[name] = [round(statistics.median(times), 4), round(sorted(times)[18], 4)]
    return result


def verify(pg, out):
    with (
        disposable_postgres(pg) as base,
        closing(connect()) as db,
        closing(connect(":memory:")) as oracle,
    ):
        db.execute("set time zone 'UTC'")
        operations.initialize(db)
        operations.initialize(oracle)
        feed, action = scenario(base / "seed", oracle)
        print(db.execute("show server_version").fetchone())
        with serve(create_app(feed)) as port:
            timed(db, port, "Initial", (50000, 0, 0, 0, 0))
            for phase, day in [
                ("baseline", date(2026, 10, 11)),
                ("updated", date(2026, 10, 13)),
            ]:
                first = phase == "baseline"
                folder = out / phase
                folder.mkdir()
                if not first:
                    ref = action["referral_id"]
                    for state in [None, None, "Under review", "Resolved"]:
                        current = workflow.snapshot(operations.detail(db, ref))
                        workflow.save(
                            db,
                            current,
                            "Demo",
                            "Synthetic check",
                            state=state,
                            outcome=None if state else "Requested documents",
                            day=date(2026, 10, 11),
                            next_date=date(2026, 10, 14),
                        )
                    feed.append(feed.changes)
                    timed(db, port, "Updates", (1, 601, 2, 2, 3))
                    timed(db, port, "Replay", (0, 0, 0, 0, 0))
                    for file in ("updates.csv", "statuses.csv"):
                        sync(oracle, base / "seed" / file)
                    event = operations.rejected(db)[1][0]
                    workflow.save(
                        db,
                        workflow.snapshot(event),
                        "Demo",
                        "Synthetic investigation",
                        state="Open",
                    )
                db.commit()
                metrics = build(base, folder, day, first)
                # Exercise the actual compiled dbt rule with a rolled-back defect.
                rule = (
                    folder / "target/compiled/referral_bi/tests/check_rules.sql"
                ).read_text()
                db.execute(
                    "update analytics.fact_referrals set flagged=1-flagged where referral_id=%s",
                    ("REF000001",),
                )
                require(
                    db.execute(rule).fetchall() == [("REF000001",)], "injected defect"
                )
                db.rollback()
                require(not db.execute(rule).fetchall(), "rollback")
                metrics["totals"] = reconcile(db, oracle, day, first)
                metrics["query_ms"] = measure(db)
                metrics["csv_seconds"] = export(db, folder)
                db.commit()
                print(phase, metrics, flush=True)
                (folder / "metrics.json").write_text(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pg-bin", type=Path)
    cli.add_argument("--analytics-only", action="store_true")
    args = cli.parse_args()
    pg = (
        args.pg_bin
        or next(
            (ROOT / ".venv/pg-tools").glob(
                "lib/python*/site-packages/pgserver/pginstall/bin"
            )
        )
    ).resolve()
    for key in ("DATABASE_URL", "TEST_POSTGRES"):
        os.environ.pop(key, None)
    if not args.analytics_only:
        subprocess.run(
            [sys.executable, "verify_milestone_3.py", "--pg-bin", pg, "--browser"],
            cwd=ROOT,
            check=True,
        )
    (ROOT / "generated").mkdir(exist_ok=True)
    output = Path(mkdtemp(prefix="bi-", dir=ROOT / "generated"))
    print(output, flush=True)
    verify(pg, output)
    from dashboard_check import dashboard

    dashboard(output / "baseline")
    subprocess.run([sys.executable, "verify_baseline.py"], cwd=ROOT, check=True)
    print("PASS · Milestone 4", output)
