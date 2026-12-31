"""Reproduce the local controlled comparison in a fresh directory."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from pipeline import ROOT
from study.run import run


def workbook(out, node):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "node_modules").symlink_to(
            node / "node_modules", target_is_directory=True
        )
        script = shutil.copy(ROOT / "study/tracker.mjs", folder)
        destination = ROOT / "outputs" / out.name
        destination.mkdir(exist_ok=False)
        book = destination / "Tracker.xlsx"
        subprocess.run(
            [node / "bin/node", script, out, book],
            check=True,
            env={**os.environ, "TZ": "UTC"},
        )
        with ZipFile(book) as z:
            assert z.testzip() is None
            xml = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
            assert not xml.findall(".//{*}c[@t='e']")
            assert len(xml.findall(".//{*}f")) == 961
            assert len(xml.findall(".//{*}dataValidation")) == 3
            assert len(xml.findall(".//{*}conditionalFormatting")) == 3
            assert len(xml.findall(".//{*}pane")) == 1
            assert (
                ET.fromstring(z.read("xl/tables/table1.xml")).find("{*}autoFilter")
                is not None
            )
            tags = [e.tag.split("}")[-1] for e in xml]
            order = [
                "sheetViews",
                "sheetFormatPr",
                "cols",
                "sheetData",
                "conditionalFormatting",
                "dataValidations",
                "hyperlinks",
                "printOptions",
                "pageMargins",
                "pageSetup",
                "drawing",
                "tableParts",
            ]
            assert [order.index(k) for k in tags if k in order] == sorted(
                order.index(k) for k in tags if k in order
            )
        print(book)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable verification")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-only", action="store_true")
    parser.add_argument("--pg-bin")
    parser.add_argument("--node-root",type=Path, help="Optional Node runtime for the workbook example")
    parser.add_argument("--plot-python", default=sys.executable)
    args = parser.parse_args()
    for key in ("DATABASE_URL", "TEST_POSTGRES", "PYTHONOPTIMIZE"):
        os.environ.pop(key, None)
    if not args.study_only:
        subprocess.run(
            [
                sys.executable,
                "verify_milestone_4.py",
                *(["--pg-bin", args.pg_bin] if args.pg_bin else []),
            ],
            cwd=ROOT,
            check=True,
        )
    else:
        subprocess.run(
            [sys.executable, "-m", "unittest", "test_study"], cwd=ROOT, check=True
        )
    (ROOT / "generated").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="study-", dir=ROOT / "generated"))
    print(out, flush=True)
    run(out)
    subprocess.run([args.plot_python, ROOT / "study/report.py", out], check=True)
    if args.node_root:
        workbook(out, args.node_root.resolve())
    else:
        print('Optional workbook skipped. Supply --node-root to enable it.')
    subprocess.run([sys.executable, "verify_baseline.py"], cwd=ROOT, check=True)
    print("PASS · Milestone 5", out)
