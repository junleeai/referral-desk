"""Reproduce the two demo snapshots without accessing any persistent database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
from pipeline import ROOT, SAMPLE, UPDATE, connect, export, queue, sync

def read_csv(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.reader(source))

def main():
    db = connect(":memory:")
    try:
        with TemporaryDirectory() as temp:
            for name, batch in [("baseline", SAMPLE), ("updated", UPDATE)]:
                counts = sync(db, batch)
                rows = queue(db)
                actual = Path(temp) / (name + ".csv")
                export(rows, actual)
                if read_csv(actual) != read_csv(ROOT / "outputs" / actual.name):
                    raise AssertionError(f"{name} differs from the reference export")
                print(name, counts, "due", sum(x["due"] for x in rows),
                      "review", sum(bool(x["issues"]) for x in rows))
            if sync(db, UPDATE)["unchanged"] != 4 or sync(db, SAMPLE)["stale"] != 3:
                raise AssertionError("Replay or stale update handling changed")
            print("PASS: both snapshots match, repeat and stale events handled.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
