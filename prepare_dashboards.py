"""Reproduce the approved CSVs locally or import verified dbt and study runs."""

import argparse
import os
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from generate import generate
from pipeline import AS_OF, connect, queue, sync
from tableau.acceptance import verify
from tableau.prepare import HEADERS, STUDY, benchmark, experiment, read, write


def snapshot(folder):
    generate(50000, 42, folder / "seed")
    with closing(connect(":memory:")) as db:
        sync(db, folder / "seed/initial.csv")
        records = queue(db)
    for x in sorted(records, key=lambda r: r["referral_id"]):
        age = (AS_OF - date.fromisoformat(x["created_date"])).days
        band = (
            "0–6" if age < 7 else "7–13" if age < 14 else "14–29" if age < 30 else "30+"
        )
        due = x["due_date"]
        yield [
            x["referral_id"],
            x["clinic_id"].replace("_", " "),
            x["specialty"],
            x["created_date"],
            x["as_of"],
            x["status"],
            age,
            band,
            due,
            int(x["status"] == "Pending"),
            int(bool(due) and due < x["as_of"]),
            int(due == x["as_of"]),
            int(bool(x["issues"])),
            int(x["documents_complete"] == "no"),
            int(not x["patient_id"]),
            int(not x["diagnosis_code"]),
            x["possible_duplicate"],
        ]


def prepare(bi=None, study=None):
    from dashboards import DATA, check_bytes

    DATA.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATA) as tmp:
        folder = Path(tmp)
        rows = benchmark(bi / "baseline") if bi else list(snapshot(folder))
        print(write(folder / "ReferralSnapshot.csv", HEADERS, rows), flush=True)
        verify(folder / "ReferralSnapshot.csv")
        if study is None:
            from study.run import run

            study = folder / "study"
            study.mkdir()
            run(study)
        print(write(folder / "WorkflowRuns.csv", STUDY, experiment(study)))
        cols = "seed rule tp fp fn reviews unreachable".split()
        pairs = [
            [r[c] for c in cols]
            for r in read(study / "pairs.csv")
            if r["split"] == "test"
        ]
        print(write(folder / "PairTrials.csv", cols, pairs))
        for path in folder.glob("*.csv"):
            check_bytes(path.name, path.read_bytes())
        for path in folder.glob("*.csv"):
            path.replace(DATA / path.name)
    print("Validated dashboard inputs", DATA)


if __name__ == "__main__":
    for key in ("DATABASE_URL", "TEST_POSTGRES"):
        os.environ.pop(key, None)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bi", type=Path)
    parser.add_argument("--study", type=Path)
    prepare(**vars(parser.parse_args()))
