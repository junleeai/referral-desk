"""Reproduce the local worklist checks. Optional isolated Chrome and PostgreSQL measurements."""

import argparse
from contextlib import closing
import math
import os
from pathlib import Path
import socket
import sqlite3
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import operations as o
from pipeline import connect, sync, ROOT, run
from generate import generate
from scale_demo import copy_app, seed, server
from test_operations import follow, race
from verify_postgres import disposable_postgres
from workflow import snapshot, save


def show(label, samples):
    print(
        f"{label} n={len(samples)} median={median(samples):.2f} p95={sorted(samples)[math.ceil(0.95 * len(samples)) - 1]:.2f} ms",
        flush=True,
    )


def benchmark(db, factory, source):
    o.initialize(db)
    sync(db, source)
    totals, clinics = o.overview(db)
    assert [totals[k] for k in ("total", "pending", "overdue", "today", "flagged", "duplicates")] == [
        50000,
        22624,
        16913,
        706,
        9292,
        1174,
    ]
    for clinic, counts in clinics.items():
        total, _, rows = o.page(db, o.Filters(clinic=clinic))
        assert total == counts["total"] and all(r["clinic_id"] == clinic for r in rows)
    f = o.Filters(clinic="Clinic_A", status="Pending", specialty="Cardiology", due="Overdue")
    assert o.page(db, f)[0] == len(o.export_csv(db, f).splitlines()) - 1 > 0
    assert o.page(db, o.Filters(review="Unresolved"))[0] == 9292
    assert o.monitor(db) == ([], None, 0)
    key = "REF001640"
    jobs = {
        "first page": lambda: o.page(db, o.Filters()),
        "page 501": lambda: o.page(db, o.Filters(), 501),
        "search": lambda: o.page(db, o.Filters(term=key)),
        "filter": lambda: o.page(db, f),
        "dashboard": lambda: o.overview(db),
        "detail": lambda: o.detail(db, key),
    }
    for label, fn in jobs.items():
        fn()
        samples = []
        for _ in range(20):
            start = time.perf_counter()
            fn()
            samples.append((time.perf_counter() - start) * 1000)
        show(label, samples)
    samples = []
    for _ in range(20):
        token = snapshot(o.detail(db, key))
        db.commit()
        start = time.perf_counter()
        follow(db, token)
        samples.append((time.perf_counter() - start) * 1000)
    show("save", samples)
    token = snapshot(o.detail(db, key))
    db.commit()
    assert race(factory, token) == ["conflict", "saved"]
    assert len(o.history(db, key)[1]) == 21
    token = snapshot(o.detail(db, key))
    db.commit()
    save(db, token, "Staff", "Checked", state="Resolved")
    assert o.page(db, o.Filters(review="Resolved"))[0] == 1
    assert o.page(db, o.Filters(review="Unresolved"))[0] == 9291
    sync(db, source.parent / "updates.csv")
    assert len(o.history(db, key)[1]) == 21 and o.detail(db, key)["review_state"] is None
    assert len(o.review_log(db, "referral", key)) == 1
    print(
        "PASS · clinic counts, filters, exports, concurrent submissions and retained history", flush=True
    )


def chrome(folder, output):
    from browser_check import exercise

    copy_app(folder)
    seed(folder)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen(server(port), cwd=folder)
    try:
        for _ in range(150):
            with socket.socket() as conn:
                if not conn.connect_ex(("127.0.0.1", port)):
                    break
            time.sleep(0.1)
        for label, samples in exercise(port, output).items():
            show("browser " + label, samples)
        with closing(connect(folder / "referrals.db")) as db:
            assert run(
                db, "SELECT referral_id,COUNT(*) FROM actions GROUP BY referral_id"
            ).fetchall() == [("REF001640", 5)]
            print("PASS · Chrome saved all five actions to the selected referral only")
    finally:
        process.terminate()
        process.wait(timeout=20)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pg-bin", type=Path)
    cli.add_argument("--browser", action="store_true")
    cli.add_argument("--screenshots", type=Path, help="New directory for Chrome captures")
    args = cli.parse_args()
    for key in ("DATABASE_URL", "TEST_POSTGRES"):
        os.environ.pop(key, None)
    cmd = [sys.executable, "verify_milestone_2.py"]
    if args.pg_bin:
        cmd.extend(["--pg-bin", str(args.pg_bin.resolve())])
    subprocess.run(cmd, cwd=ROOT, check=True)
    with TemporaryDirectory() as temp:
        base = Path(temp)
        generate(50000, 42, base / "seed")
        source = base / "seed/initial.csv"
        print("SQLite", sqlite3.sqlite_version)

        def factory():
            return connect(base / "workspace.db")

        with closing(factory()) as db:
            benchmark(db, factory, source)
        if args.pg_bin:
            with disposable_postgres(args.pg_bin.resolve()), closing(connect()) as db:
                print("PostgreSQL", run(db, "SHOW server_version").fetchone()[0])
                benchmark(db, connect, source)
        if args.browser or args.screenshots:
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=False)
            chrome(base, args.screenshots)
        else:
            print("Chrome skipped. Use --browser with local Chrome and Playwright installed.")
    print("PASS · Milestone 3")
