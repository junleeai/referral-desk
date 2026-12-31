"""Start an isolated 50K workspace. Closing the server discards the demo."""

from contextlib import closing
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from pipeline import ROOT, connect
from generate import generate


def copy_app(folder):
    for name in (
        "app.py",
        "dashboards.py",
        "dashboard_ui.py",
        "dashboard.css",
        "desk.css",
        "operations.py",
        "workflow.py",
        "presentation.py",
        "pipeline.py",
        "ehr_sync.py",
        "ehr_mapping.py",
        "check_ui.py",
        ".streamlit/config.toml",
    ):
        (folder / name).parent.mkdir(exist_ok=True)
        shutil.copy(ROOT / name, folder / name)
    from dashboards import DATA, DIGESTS

    if DATA.exists():
        output = folder / "generated/dashboards"
        output.mkdir(parents=True, exist_ok=True)
        for name in DIGESTS:
            if (DATA / name).is_file():
                shutil.copy(DATA / name, output)
    shutil.copytree(ROOT / "sql", folder / "sql")
    (folder / "data").mkdir()
    for name in ("synthetic_referrals_01.csv", "updates.csv"):
        shutil.copy(ROOT / "data" / name, folder / "data" / name)


def seed(folder):
    from ehr_api import Feed, create_app, serve
    from ehr_mapping import resources
    from ehr_sync import sync_once

    generate(50000, 42, folder / "generated")
    feed = Feed(resources(folder / "generated/initial.csv"))
    feed.append(
        [
            {"resourceType": "Patient"},
            dict(feed.events[0], subject={}),
            dict(feed.events[1], status="draft"),
        ]
    )
    with closing(connect(folder / "referrals.db")) as db, serve(create_app(feed)) as port:
        print(sync_once(db, port, limit=500, timeout=20), flush=True)


def server(port):
    return [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "app.py",
        "--server.address=127.0.0.1",
        "--server.headless=true",
        f"--server.port={port}",
    ]


if __name__ == "__main__":
    os.environ.pop("DATABASE_URL", None)
    with TemporaryDirectory() as d:
        folder = Path(d)
        copy_app(folder)
        seed(folder)
        subprocess.run(server(8511), cwd=folder, check=True)
