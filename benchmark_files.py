"""File boundaries shared by the synthetic benchmark commands."""
from hashlib import sha256
import json
from pathlib import Path

from pipeline import ROOT

INPUTS = ("initial.csv", "updates.csv", "malformed.csv", "truth.json")
REPORTS = ("summary.json", "report.md")


def run_folder(path):
    folder = Path(path).resolve()
    # Inside the project only the ignored generated/ tree is for benchmarks.
    # Check real ancestors too, for case-insensitive filesystem aliases.
    for parent in (folder, *folder.parents):
        if parent.exists() and parent.samefile(ROOT):
            subpath = folder.relative_to(parent)
            if not subpath.parts or subpath.parts[0] != "generated":
                raise ValueError("Choose a run under generated/ or outside the project")
    for name in (*INPUTS, "manifest.json", *REPORTS):
        target = folder / name
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise ValueError(f"Unsafe benchmark file: {target}")
    return folder


def json_text(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def hashes(folder):
    return {name: sha256((folder / name).read_bytes()).hexdigest() for name in INPUTS}
