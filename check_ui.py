"""Preserve original demo assertions and exercise explicit navigation in a disposable copy."""

from pathlib import Path
import tempfile
import os
import subprocess
import sys
from streamlit.testing.v1 import AppTest

if __name__ == "__main__" and len(sys.argv) == 1:
    from scale_demo import copy_app

    with tempfile.TemporaryDirectory() as d:
        copy_app(Path(d))
        env = os.environ.copy()
        env.pop("DATABASE_URL", None)
        subprocess.run([sys.executable, "check_ui.py", "test"], cwd=d, env=env, check=True)
elif __name__ == "__main__":
    from pipeline import connect, queue

    a = AppTest.from_file("app.py", default_timeout=20).run()

    def click(label):
        next(b for b in a.button if b.label == label).click().run()
        assert not a.exception and not a.error, a.error

    def totals(total, due=None, clinic=None):
        db = connect()
        rows = [r for r in queue(db) if not clinic or r["clinic_id"] == clinic]
        db.close()
        assert len(rows) == total
        if due is not None:
            assert sum(r["due"] for r in rows) == due
        assert any(f">{total}</b>" in x.body for x in a.get("html"))

    totals(12, 4)
    click("Referral worklist")
    a.text_input[0].input("REF003").run()
    click("Open details")
    a.text_input[1].input("Staff C")
    a.text_area[0].input("Requested missing document")
    click("Save follow-up")
    assert a.success
    click("Overview")
    totals(12, 3)
    click("Sync monitor")
    click("Sync sample updates")
    click("Overview")
    totals(13)
    a.sidebar.selectbox[0].select("Clinic_A").run()
    totals(4, clinic="Clinic_A")
    click("Referral details")
    assert not a.text_area
    print("UI smoke test passed")

    # Two stale browser sessions must not silently overwrite an intervening action.
    def open_case(alias):
        session = AppTest.from_file("app.py", default_timeout=20).run()
        session.button(key="nav_description").click().run()
        session.text_input(key="lookup").input("REF003")
        next(b for b in session.button if b.label == "Find referral").click().run()
        session.text_input[1].input(alias)
        session.text_area[0].input("Second attempt")
        return session

    first = open_case("Team 1")
    second = open_case("Team 2")
    for session in (first, second):
        next(b for b in session.button if b.label == "Save follow-up").click().run()
    assert first.success and second.error and "changed" in second.error[0].value
    third = open_case("Team 3")
    third.sidebar.selectbox[0].select("Clinic_A").run()
    assert not third.text_area
    db = connect()
    assert db.execute("SELECT referral_id, actor FROM actions ORDER BY logged_utc").fetchall() == [
        ("REF003", "Staff C"),
        ("REF003", "Team 1"),
    ]
    db.close()
    print("PASS · stale UI submission blocked, switching clinic discarded unsaved form")
