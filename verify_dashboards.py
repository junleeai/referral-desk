"""Independent CSV checks for all three dashboards, including the pair study."""

import argparse
from collections import Counter
import csv
import re
from datetime import date
from math import isclose, sqrt
from pathlib import Path
from time import perf_counter

import dashboards as d
from tableau.acceptance import verify


def read(name):
    with (d.DATA / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def check_snapshot():
    name = "ReferralSnapshot.csv"
    verify(d.DATA / name)
    source = read(name)
    data = d.load(name)
    assert len(source) == len(set(r["Referral ID"] for r in source)) == 50000
    ranges = [("2026-08-05", "2026-10-11"), ("2026-10-11",) * 2, ("2026-08-05",) * 2]
    all_clinics = sorted(set(r["Clinic"] for r in source))
    specialties = sorted(set(r["Specialty"] for r in source))
    tested = 0
    for clinic in [[], *[[c] for c in all_clinics], all_clinics[:2]]:
        for specialty in [[], *[[s] for s in specialties], specialties[2:]]:
            for dates in ranges:
                rows = [
                    r
                    for r in source
                    if (not clinic or r["Clinic"] in clinic)
                    and (not specialty or r["Specialty"] in specialty)
                    and dates[0] <= r["Created Date"] <= dates[1]
                ]
                selection = d.cohort(data, clinic, specialty, dates)
                assert selection["Referral ID"].tolist() == [
                    r["Referral ID"] for r in rows
                ]
                pending = [r for r in rows if r["Status"] == "Pending"]
                n, p = len(rows), len(pending)
                ages = [
                    (
                        date.fromisoformat(r["Check Date"])
                        - date.fromisoformat(r["Created Date"])
                    ).days
                    for r in pending
                ]
                late = sum(r["Due Date"] < r["Check Date"] for r in pending)
                today = sum(r["Due Date"] == r["Check Date"] for r in pending)
                flags = sum(
                    any(
                        r[f] == "1"
                        for f in (
                            "Missing Docs",
                            "Missing ID",
                            "Missing Code",
                            "Duplicate Flag",
                        )
                    )
                    for r in rows
                )
                missing = sum(r["Missing Docs"] == "1" for r in rows)
                expected = dict(
                    total=n,
                    pending=p,
                    late=late,
                    today=today,
                    quality=flags,
                    missing=missing,
                    duplicates=sum(r["Duplicate Flag"] == "1" for r in rows),
                    pending_rate=p / n if n else None,
                    late_rate=late / p if p else None,
                    quality_rate=flags / n if n else None,
                    due=late + today,
                    due_rate=(late + today) / p if p else None,
                    docs=(n - missing) / n if n else None,
                    avg=sum(ages) / p if p else None,
                    old=sum(x >= 30 for x in ages),
                    no_id=sum(r["Missing ID"] == "1" for r in pending),
                    no_docs=sum(r["Missing Docs"] == "1" for r in pending),
                )
                assert d.metrics(selection) == expected, (clinic, specialty, dates)
                for field in ("Status", "Age Band"):
                    counts = Counter(r[field] for r in rows)
                    displayed = d.distribution(selection, field)
                    assert sum(displayed) == n and all(
                        counts[k] == v for k, v in displayed.items()
                    )
                tested += 1
    print(
        f"PASS · {tested} benchmark cohorts × {len(expected)} metrics plus status and aging distributions"
    )


def average(xs):
    return sum(xs) / len(xs)


def compare_interval(values, shown):
    assert len(values) == 30
    center = average(values)
    delta = 2.04523 * sqrt(sum((x - center) ** 2 for x in values) / (29 * 30))
    for a, b in zip((center, center - delta, center + delta), shown, strict=True):
        assert isclose(a * 100, b, abs_tol=1e-10), (a, b)


def check_study():
    name = "WorkflowRuns.csv"
    source = read(name)
    data = d.load(name)
    levels = d.experiment(data)
    assert len(source) == 1080 and set(data.Scenario) == set(d.SCENARIOS)
    for scenario in d.SCENARIOS:
        samples = {}
        for arm in d.ARMS:
            samples[arm] = {}
            for row in source:
                if row["Scenario"] != scenario or row["Workflow"] != arm:
                    continue
                batch, due = int(row["Batch Size"]), int(row["True Due"])
                assert batch == (480 if scenario == "Volume" else 240)
                assert int(row["Inspection Slots"]) == (
                    15 if scenario == "Limited" else 60
                )
                samples[arm][row["Seed"]] = [
                    int(row["Correct Status"]) / batch,
                    int(row["Missed Due"]) / due,
                    int(row["Matched Records"]) / batch,
                    int(row["Uninspected Due"]) / due,
                ]
            assert len(samples[arm]) == 30
            for values, actual in zip(
                zip(*samples[arm].values()), levels.loc[(scenario, arm)], strict=True
            ):
                assert isclose(average(values), actual, abs_tol=1e-12)
        gaps = d.gaps(data[data.Scenario == scenario])
        for i, k in enumerate(["Status", "Miss", "Reconciliation", "Inspection"]):
            compare_interval(
                [
                    v[i] - samples["Enhanced Excel"][seed][i]
                    for seed, v in samples["ReferralDesk"].items()
                ],
                gaps[k],
            )
    print(
        "PASS · 144 workflow means and 48 paired intervals recomputed from run counts"
    )


def check_pairs():
    name = "PairTrials.csv"
    rows = read(name)
    result, ci = d.pair_results(d.load(name))
    assert len(rows) == 150
    scores = {}
    for rule in ("W0", "W1", "W3", "W7", "S6"):
        values = []
        scores[rule] = {}
        for r in rows:
            if r["rule"] != rule:
                continue
            tp, fp, fn = map(int, (r["tp"], r["fp"], r["fn"]))
            precision, recall = tp / (tp + fp), tp / (tp + fn)
            f1 = 2 * precision * recall / (precision + recall)
            scores[rule][r["seed"]] = f1
            values.append([precision, recall, f1, tp + fp, tp, fp, fn])
        assert len(scores[rule]) == 30
        for i, (column, actual) in enumerate(
            zip(zip(*values), result.loc[rule], strict=True)
        ):
            assert isclose(
                average(column) if i < 4 else sum(column), actual, abs_tol=1e-12
            )
    compare_interval([v - scores["W7"][s] for s, v in scores["S6"].items()], ci)
    assert result.loc["S6", "fp"] - result.loc["W0", "fp"] == 687
    print("PASS · 35 held-out rule measures and paired F1 interval")


def check_widgets():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_string(
        """
import streamlit as st
from dashboards import VIEWS
from dashboard_ui import show
show(st.radio("View",list(VIEWS),key="view"))
""",
        default_timeout=20,
    ).run()

    def html():
        assert not app.exception and not app.error
        return "".join(el.body for el in app.get("html"))

    def displayed_rows():
        cells = re.findall(r"<tbody>(.*?)</tbody>", html(), re.S)
        return [
            [
                re.sub(r"<[^>]*>", "", cell)
                for cell in re.findall(r"<td [^>]+>(.*?)</td>", row)
            ]
            for table in cells
            for row in re.findall(r"<tr>(.*?)</tr>", table)
        ]

    workload, quality, _ = verify(d.DATA / "ReferralSnapshot.csv")
    assert ">50,000</b>" in html()
    assert displayed_rows() == [
        ["Clinic " + w[0], w[1], w[2], w[4], w[5], w[6], q[1]]
        for w, q in zip(workload[1:-1], quality[1:-1])
    ]
    app.multiselect(key="rd_clinics").select("Clinic D")
    app.multiselect(key="rd_specialties").select("Cardiology")

    def select(day):
        app.date_input(key="rd_dates").set_value([day, day]).run()

    select(date(2026, 10, 11))
    assert ">42</b>" in html() and ">11</b>" in html()
    select(date(2026, 8, 5))
    assert "No pending referrals" in html() and ">1</b>" in html()
    app.radio[0].set_value("Clinic Operations").run()
    assert "No pending work" in html()
    app.multiselect(key="rd_clinics").set_value(["Clinic A"]).run()
    assert (
        app.info and not app.get("download_button") and 'class="rd-card"' not in html()
    )
    app.button(key="rd_reset").click().run()
    assert ">17,619</b>" in html()
    expected_rows = []
    for w in workload[1:-1]:
        marker = "▲ " if float(w[5][:-1]) > float(workload[-1][5][:-1]) else ""
        expected_rows.append(["Clinic " + w[0], *w[1:5], marker + w[5], *w[6:8]])
    for w, q in zip(workload[1:-1], quality[1:-1]):
        expected_rows.append(["Clinic " + w[0], w[9], q[5], q[6], q[3], q[4]])
    assert displayed_rows() == expected_rows
    runs = d.load("WorkflowRuns.csv")
    levels = d.experiment(runs)
    app.radio[0].set_value("Workflow Evaluation").run()
    for key in d.SCENARIOS:
        app.selectbox(key="rd_scenario").select(key).run()
        content = html()
        assert displayed_rows()[:3] == [
            [arm, *[f"{rate:.2%}" for rate in levels.loc[(key, arm)]]] for arm in d.ARMS
        ]
        intervals = d.gaps(runs[runs.Scenario == key])
        for metric in ["Status", "Miss", "Reconciliation"]:
            x, lo, hi = intervals[metric]
            assert f"{x:+.2f} pp" in content and f"{lo:+.2f} to {hi:+.2f}" in content
        assert (
            f"<b>{key}</b>" in content and "20.78%" in content and "84.42%" in content
        )
        assert ("480 referrals per run" in content) == (key == "Volume")
    app.radio[0].set_value("Executive Overview").run()
    assert ">50,000</b>" in html()
    print(
        "PASS · date boundaries, no pending, empty results, reset, all 12 scenarios and fixed adverse panels"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run verification without -O")
    cli = argparse.ArgumentParser()
    cli.add_argument("--browser", action="store_true")
    cli.add_argument("--screenshots", type=Path)
    args = cli.parse_args()
    start = perf_counter()
    check_snapshot()
    check_study()
    check_pairs()
    print(f"Independent metric checks {perf_counter() - start:.2f} s")
    check_widgets()
    if args.browser or args.screenshots:
        from dashboard_browser import run

        run(args.screenshots)
