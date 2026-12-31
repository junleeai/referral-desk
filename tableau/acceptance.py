"""Reconcile the published acceptance tables with the exported referral snapshot."""

import csv
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs" / "tableau"


def clinic_values(records):
    pending = [row for row in records if row["Status"] == "Pending"]
    n, p = len(records), len(pending)

    def total(field, rows=records):
        return sum(int(row[field]) for row in rows)

    late = total("Overdue Flag")
    today = total("Today Flag")
    missing = total("Missing Docs")
    ages = [int(row["Age Days"]) for row in pending]
    return {
        "All": f"{n:,}",
        "Pending": f"{p:,}",
        "Pending rate": f"{p / n:.2%}" if n else "—",
        "Overdue": f"{late:,}",
        "Overdue rate": f"{late / p:.2%}" if p else "—",
        "Today": f"{today:,}",
        "Due inclusive": f"{late + today:,}",
        "Mean pending age": f"{sum(ages) / p:.1f} d" if p else "—",
        "Pending 30+": f"{sum(age >= 30 for age in ages):,}",
        "Quality flags": f"{total('Quality Flag'):,}",
        "Docs complete": f"{(n - missing) / n:.2%}" if n else "—",
        "Missing docs": f"{missing:,}",
        "Duplicate rows": f"{total('Duplicate Flag'):,}",
        "Pending missing docs": f"{total('Missing Docs', pending):,}",
        "Pending missing ID": f"{total('Missing ID', pending):,}",
    }


def expected_tables(snapshot):
    with snapshot.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream))
    if {r["Clinic"] for r in data} != {f"Clinic {k}" for k in "ABCD"}:
        raise ValueError("Unexpected clinic coverage")
    values = {
        k: clinic_values([r for r in data if r["Clinic"] == f"Clinic {k}"])
        for k in "ABCD"
    }
    values["Total"] = clinic_values(data)
    keys = list(values["Total"])
    tables = []
    for fields in (keys[:9], keys[9:]):
        tables.append(
            [
                ["Clinic", *fields],
                *[[k, *(row[f] for f in fields)] for k, row in values.items()],
            ]
        )
    filters = [
        [
            "Clinic D · Cardiology",
            "All",
            "Pending",
            "Overdue",
            "Today",
            "Quality flags",
            "Overdue rate",
            "Mean pending age",
        ]
    ]
    for date in ("2026-10-11", "2026-08-05"):
        selected = clinic_values(
            [
                r
                for r in data
                if r["Clinic"] == "Clinic D"
                and r["Specialty"] == "Cardiology"
                and r["Created Date"] == date
            ]
        )
        filters.append([date, *(selected[f] for f in filters[0][1:])])
    return [*tables, filters]


def reconcile(actual, expected):
    if len(actual) != len(expected):
        raise ValueError("Missing or unexpected clinic acceptance table")
    for rows, ref in zip(actual, expected):
        if len(rows) != len(ref) or rows[0] != ref[0]:
            raise ValueError(f"Incorrect acceptance table layout for {ref[0]}")
        for row, target in zip(rows[1:], ref[1:]):
            if len(row) != len(target):
                raise ValueError(f"Incorrect field count for {target[0]}")
            for label, shown, computed in zip(ref[0], row, target):
                if shown != computed:
                    raise ValueError(
                        f"{target[0]} {label} shows {shown}, CSV gives {computed}"
                    )


def verify(snapshot):
    section = (
        (DOCS / "CHECKS.md")
        .read_text(encoding="utf-8")
        .split("## Clinic Operations\n")[1]
        .split("\n## ")[0]
    )
    tables = []
    for block in section.split("\n\n"):
        if block.startswith("|"):
            tables.append(
                [
                    [cell.strip() for cell in line.strip("|").split("|")]
                    for i, line in enumerate(block.splitlines())
                    if i != 1
                ]
            )
    expected = expected_tables(snapshot)
    reconcile(tables, expected)
    return expected
