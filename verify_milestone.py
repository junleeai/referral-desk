"""Reproduce the benchmark twice in isolation, independent of existing run files."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from benchmark_files import INPUTS, json_text
from evaluate import evaluate, report
from generate import generate
from pipeline import ROOT


def normalized(folder):
    # Check the actual saved outputs before neutralizing only the timing values.
    outputs = {p.name: p.read_bytes() for p in folder.iterdir()}
    data = json.loads(outputs["summary.json"])
    if outputs["summary.json"] != json_text(data).encode():
        raise AssertionError("Summary JSON serialization changed")
    if outputs["report.md"] != report(data).encode():
        raise AssertionError("Markdown disagrees with saved summary")
    data["seconds"] = dict.fromkeys(data["seconds"], 0)
    outputs["summary.json"] = json_text(data).encode()
    outputs["report.md"] = report(data).encode()
    return outputs


def verify_runs(base, rows):
    first, repeat, other = (base / name for name in ("first", "repeat", "other"))
    for folder in (first, repeat):
        start = perf_counter()
        generate(rows, 42, folder)
        elapsed = perf_counter()-start
        summary = evaluate(folder)
        print(f"{folder.name} · generation {elapsed:.4f}s · evaluation {summary['seconds']['evaluation']:.4f}s")
    a, b = normalized(first), normalized(repeat)
    if a.keys() != {*INPUTS, "manifest.json", "summary.json", "report.md"} or a != b:
        raise AssertionError("Seed 42 outputs missing or inconsistent")
    generate(rows, 43, other)
    if a["initial.csv"] == (other / "initial.csv").read_bytes():
        raise AssertionError("Seed 43 did not change the sample")
    print(f"PASS · {rows:,} rows · all seven files match except timings · seed 43 changes the sample")
    return (first / "report.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    # Explicitly isolate the legacy optional database test as well.
    env = os.environ.copy()
    for key in ("DATABASE_URL", "TEST_POSTGRES"):
        env.pop(key, None)
    for args in (["verify_baseline.py"], ["-m", "unittest", "discover", "-v"]):
        subprocess.run([sys.executable, *args], cwd=ROOT, env=env, check=True)
    with TemporaryDirectory() as temp:
        print(verify_runs(Path(temp), 50000))
