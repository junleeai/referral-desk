"""Release tests. Run with only requirements.txt installed in a fresh checkout."""

import os
import sys
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import dashboards as d
import public_data
import verify_dashboards as independent

ROOT = Path(__file__).resolve().parent


def fingerprint():
    return {
        f.relative_to(ROOT): hashlib.sha256(f.read_bytes()).digest()
        for f in ROOT.rglob("*")
        if f.is_file()
        and not any(
            part.startswith(".") or part in ("generated", "__pycache__")
            for part in f.relative_to(ROOT).parts
        )
    }


def verify_metrics():
    # Keep the independent CSV reader and reference calculations from Phase 2.
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        manifest = json.loads((public_data.BUNDLE / "manifest.json").read_text())
        assert set(manifest) == {n + ".gz" for n in d.DIGESTS}
        for name in d.DIGESTS:
            raw = public_data.release_bytes(name)
            assert manifest[name + ".gz"] == dict(
                rows=len(raw.splitlines()) - 1,
                bytes_uncompressed=len(raw),
                sha256_uncompressed=hashlib.sha256(raw).hexdigest(),
            )
            (folder / name).write_bytes(raw)
        with (
            patch.object(d, "DATA", folder),
            patch.object(d, "load", public_data.load_release),
        ):
            independent.check_snapshot()
            independent.check_study()
            independent.check_pairs()
            independent.check_widgets()
        with patch.object(public_data, "BUNDLE", folder):
            for bad in ["missing", "../README.md", "ReferralSnapshot.csv"]:
                try:
                    public_data.release_bytes(bad)
                except ValueError:
                    continue
                raise AssertionError("Unexpected fallback")
            import gzip

            (folder / "ReferralSnapshot.csv.gz").write_bytes(
                gzip.compress(b"not the approved release")
            )
            try:
                public_data.release_bytes("ReferralSnapshot.csv")
            except ValueError:
                return
            raise AssertionError("Changed bundle accepted")


def check_read_only():
    attempts = []

    def audit(event, args):
        denied = event in {
            "sqlite3.connect",
            "socket.connect",
            "socket.getaddrinfo",
            "subprocess.Popen",
            "os.system",
        }
        if event == "open" and isinstance(args[0], (str, bytes)):
            path = Path(os.fsdecode(args[0]))
            flags = args[2] or 0
            denied = path.name in (
                ".env",
                "secrets.toml",
                "credentials.json",
            ) or path.suffix in (".db", ".sqlite", ".key", ".pem")
            if flags & (
                os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
            ):
                denied = denied or path.absolute().is_relative_to(ROOT)
        if denied:
            attempts.append(event)
            raise AssertionError("Unexpected I/O " + event)

    sys.addaudithook(audit)
    app = AppTest.from_file(str(ROOT / "public_app.py"), default_timeout=30).run()

    def safe():
        assert not app.exception and not app.error and not app.warning
        assert not any(
            app.get(widget)
            for widget in (
                "text_input",
                "text_area",
                "chat_input",
                "file_uploader",
                "camera_input",
                "form",
                "audio_input",
            )
        )
        assert app.get("download_button")
        assert all(
            b.label in {*d.VIEWS, "Explore referrals", "Reset filters"}
            for b in app.button
        )

    def click(label):
        next(b for b in app.button if b.label == label).click().run()
        safe()

    safe()
    assert len(app.get("plotly_chart")) == 2
    for name in d.VIEWS:
        click(name)
        assert len(app.get("plotly_chart")) == 2
    click("Explore referrals")
    app.selectbox(key="demo_clinic").select("Clinic D").run()
    safe()
    assert any("7,005 referrals" in x.value for x in app.caption)
    app.checkbox(key="demo_quality").check().run()
    assert any("1,959 referrals" in x.value for x in app.caption)
    click("Reset filters")
    assert any("50,000 referrals" in x.value for x in app.caption)
    assert not attempts, attempts
    assert not (
        {"app", "workflow", "pipeline", "ehr_sync", "ehr_api", "operations", "psycopg"}
        & set(sys.modules)
    )
    print(
        "PASS · navigation, restricted controls, explorer, no database, network or secret-file access during AppTest"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    sys.dont_write_bytecode = True
    before = fingerprint()
    verify_metrics()
    check_read_only()
    assert fingerprint() == before
    print(
        "PASS · unchanged files, validated synthetic bundle and rejected missing/altered inputs"
    )
