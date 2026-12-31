"""Run regression tests and reconcile real loopback HTTP imports with the 50K CSV oracle."""
import argparse
from contextlib import closing
from datetime import date
from http.client import HTTPConnection
from itertools import zip_longest
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from ehr_api import Feed, create_app, serve
from ehr_mapping import resources, to_resource
import ehr_sync
from generate import generate, write_csv
from pipeline import ROOT, FIELDS, connect, log_contact, run, sync
from verify_postgres import disposable_postgres


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def compare(db, oracle):
    for query in ("SELECT * FROM referrals ORDER BY referral_id",
                  "SELECT * FROM source_history ORDER BY referral_id,updated_at_utc"):
        for i, (actual, expected) in enumerate(zip_longest(run(db, query), run(oracle, query))):
            require(actual == expected, f"CSV mismatch at row {i} in {query}")


def scenario(folder, oracle):
    generate(50000, 42, folder)
    manifest = json.loads((folder/"manifest.json").read_text())
    sync(oracle, folder/"initial.csv")
    action = manifest["action"]
    # Leave the M1 batches untouched. Add a separate, deterministic status workload.
    selected = run(oracle, """SELECT * FROM referrals WHERE status='Pending' AND referral_id<>?
                              ORDER BY referral_id LIMIT 500""", (action["referral_id"],)).fetchall()
    rows = []
    for i, row in enumerate(selected):
        status = "Scheduled" if i < 400 else "Cancelled"
        rows.append((*row[:6], status, row[7], "2026-10-12T08:00:00Z"))
    for row in rows[:100]:
        rows.append((*row[:6], "Completed", row[7], "2026-10-13T08:00:00Z"))
    write_csv(folder/"statuses.csv", [dict(zip(FIELDS, r)) for r in rows])
    changes = list(resources(folder/"updates.csv")) + [to_resource(r) for r in rows]
    # Repeat the last event, redeliver an old version, conflict, omit a field and break the shape.
    changes += [changes[-1], to_resource(selected[0]), dict(changes[-1], status="revoked"),
                {k: v for k, v in changes[-2].items() if k != "subject"}, {"resourceType": "Patient"}]
    return Feed(resources(folder/"initial.csv"), changes), action


def timed(db, port, phase, expected):
    start = perf_counter()
    result = ehr_sync.sync_once(db, port, limit=500, timeout=15)
    seconds = perf_counter() - start
    counts = tuple(result[k] for k in ehr_sync.OUTCOMES)
    require(counts == expected, f"{phase} returned {counts}, expected {expected}")
    require(sum(counts) == result["end"]-result["start"], "Event accounting")
    print(f"{phase} {seconds:.4f}s · {sum(counts)/seconds:,.1f} events/s · {result}", flush=True)


def measure(folder, db, rebuild):
    with closing(connect(":memory:")) as oracle:
        source, action = scenario(folder, oracle)
        with serve(create_app(source)) as port:
            timed(db, port, "Initial", (50000, 0, 0, 0, 0))
            compare(db, oracle)
            target = action["referral_id"]
            log_contact(db, target, action["actor"], action["note"], date.fromisoformat(action["next_contact"]))
            staff = run(db, "SELECT * FROM actions").fetchall()
            conn = HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                conn.request("POST", "/mock/advance")
                published = json.loads(conn.getresponse().read())
                require(published["published"] == 609, "Update publication")
            finally:
                conn.close()
            timed(db, port, "Incremental", (1, 601, 2, 2, 3))
            sync(oracle, folder/"updates.csv")
            sync(oracle, folder/"statuses.csv")
            compare(db, oracle)
            timed(db, port, "Idle repeat", (0, 0, 0, 0, 0))
            compare(db, oracle)
            require(run(db, "SELECT * FROM actions").fetchall() == staff, "Staff history changed")
            require(run(db, "SELECT count(*) FROM ehr_review").fetchone()[0] == 3, "Missing review")
            require(run(db, "SELECT count(*) FROM ehr_events").fetchone()[0] == 50609, "Event audit")
            timed(rebuild, port, "Fresh full rebuild", (50001, 601, 2, 2, 3))
            compare(rebuild, oracle)
            audit = """SELECT position_id,referral_id,source_version,source_utc,outcome,resource_hash,
                              digest,reason,rejected_json FROM ehr_events ORDER BY position_id"""
            for i, (left, right) in enumerate(zip_longest(run(db, audit), run(rebuild, audit))):
                require(left == right, f"Rebuild audit mismatch at {i}")
            print("PASS · CSV equality, one retained action, 50,609 audited, three in review", flush=True)


def recovery(db):
    from ehr_api import demo
    real_save = ehr_sync.save_checkpoint
    calls = []

    def interrupted(conn, seq, digest):
        real_save(conn, seq, digest)
        calls.append(seq)
        if len(calls) == 2:
            raise OSError("Controlled interruption before commit")

    with serve(create_app(demo())) as port:
        with patch.object(ehr_sync, "save_checkpoint", interrupted):
            try:
                ehr_sync.sync_once(db, port, limit=5)
            except OSError:
                require(calls == [5, 10], "Unexpected failure point")
            else:
                raise AssertionError("Expected checkpoint failure")
        require(run(db, "SELECT COUNT(*) FROM referrals").fetchone()[0] == 5, "Rollback")
        require(run(db, "SELECT end_position FROM ehr_runs WHERE state='failed'").fetchone() == (5,),
                "Failed page advanced run")
        start = perf_counter()
        stats = ehr_sync.sync_once(db, port, limit=5)
        elapsed = perf_counter()-start
        require(stats["start"] == 5 and stats["inserted"] == 7, "Resume")
        require(run(db, "SELECT COUNT(*) FROM source_history").fetchone()[0] == 12, "History")
        print(f"PASS · interruption at 10 rolled back to 5 · resumed 7 in {elapsed:.4f}s · 12 versions")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pg-bin", type=Path, help="Optional local PostgreSQL bin directory on Unix")
    args = cli.parse_args()
    for key in ("DATABASE_URL", "TEST_POSTGRES"):
        os.environ.pop(key, None)
    for script in ("verify_milestone.py", "check_ui.py"):
        subprocess.run([sys.executable, script], cwd=ROOT, check=True)
    print(f"Python {platform.python_version()} · {platform.platform()} · SQLite {sqlite3.sqlite_version}", flush=True)
    with (TemporaryDirectory() as temp, closing(connect(":memory:")) as db,
          closing(connect(":memory:")) as rebuild):
        measure(Path(temp), db, rebuild)
    with closing(connect(":memory:")) as db:
        recovery(db)
    if args.pg_bin:
        with disposable_postgres(args.pg_bin.resolve()) as base, closing(connect()) as db:
            print("PostgreSQL", run(db, "SHOW server_version").fetchone()[0], flush=True)
            # A second empty cluster exercises a full rebuild against the identical published feed.
            with disposable_postgres(args.pg_bin.resolve()), closing(connect()) as rebuild:
                measure(base / "run", db, rebuild)
        with disposable_postgres(args.pg_bin.resolve()), closing(connect()) as db:
            recovery(db)
    else:
        print("PostgreSQL skipped. Supply --pg-bin to include a private local cluster.")
    print("PASS · Milestone 2")


if __name__ == "__main__":
    main()
