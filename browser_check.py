"""Optional local Chrome regression checks on the isolated scale demo."""

from time import perf_counter
import re
from playwright.sync_api import sync_playwright


def exercise(port, output=None):
    timings = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        print("Chrome", browser.version, flush=True)
        p = browser.new_page(viewport={"width": 1440, "height": 1080})
        p.set_default_timeout(12000)

        def wait(text):
            p.get_by_text(text, exact=True).first.wait_for()

        def click(text):
            p.get_by_text(text, exact=True).first.click()

        def snap(name):
            if output:
                p.mouse.move(2, 2)
                p.wait_for_timeout(800)
                p.screenshot(path=str(output / (name + ".png")))

        def measured(name, fn, visible):
            start = perf_counter()
            fn()
            wait(visible)
            timings.setdefault(name, []).append((perf_counter() - start) * 1000)

        url = f"http://127.0.0.1:{port}"
        for _ in range(5):
            measured("load", lambda: p.goto(url), "Clinic comparison")
        snap("overview")
        p.set_viewport_size({"width": 390, "height": 844})
        p.wait_for_timeout(500)
        assert p.locator("body").evaluate("e => e.scrollWidth <= window.innerWidth")
        snap("mobile")
        p.set_viewport_size({"width": 1440, "height": 1080})
        click("Referral worklist")
        wait("50,000 referrals")
        wait("Open details")
        snap("worklist")
        # Streamlit publishes the count before replacing the pager below the grid.
        # Wait for the matching controls before issuing another navigation event.
        from playwright.sync_api import expect
        page_number = p.get_by_role("spinbutton", name="Page", exact=True)
        for _ in range(5):
            expect(page_number).to_have_value("1")
            expect(p.get_by_role("button", name="Previous", exact=True)).to_be_disabled()
            measured("page", lambda: click("Next"), re.compile("11–20 shown"))
            expect(page_number).to_have_value("2")
            click("Previous")
            wait(re.compile("1–10 shown"))
        search = p.get_by_placeholder("Referral or patient ID")

        def enter(value):
            search.fill(value)
            search.press("Enter")

        for _ in range(5):
            measured("search", lambda: enter("REF001640"), "1 referral")
            enter("")
            wait("50,000 referrals")
        for _ in range(5):
            p.get_by_role("combobox", name="Status", exact=True).click()
            measured(
                "filter",
                lambda: p.get_by_role("option", name="Pending", exact=True).click(),
                "22,624 referrals",
            )
            click("Reset filters")
            wait("50,000 referrals")
        p.wait_for_timeout(450)
        p.get_by_role("combobox", name="Clinic", exact=True).click()
        p.get_by_role("option", name="Clinic A", exact=True).click()
        wait("18,112 referrals")
        enter("REF001640")
        wait(re.compile("No referrals match"))
        p.wait_for_timeout(450)
        p.get_by_role("combobox", name="Clinic", exact=True).click()
        p.get_by_role("option", name="All clinics", exact=True).click()
        wait("1 referral")
        with p.expect_download() as downloading:
            click("Export CSV")
        import csv

        with downloading.value.path().open(encoding="utf-8-sig") as file:
            assert [r["referral_id"] for r in csv.DictReader(file)] == ["REF001640"]
        click("Open details")
        wait("Log follow-up")
        snap("details")
        click("Follow-ups")
        wait("22,624 referrals")
        wait("Open details")
        snap("followups")
        click("Quality review")
        wait("9,292 referrals")
        snap("quality")
        click("Sync monitor")
        wait("Review rejected events")
        snap("sync")
        click("Review rejected events")
        wait("3 rejected events")
        snap("investigations")
        # Exercise the actual submit button after the read-only screenshots.
        click("Referral worklist")
        wait("1 referral")
        for i in range(5):
            measured("detail", lambda: click("Open details"), "Log follow-up")
            p.get_by_label("Staff alias", exact=True).first.fill("Team C")
            p.get_by_label("Action note", exact=True).first.fill(f"Synthetic attempt {i + 1}")
            measured(
                "submit", lambda: click("Save follow-up"), "Follow-up saved for referral REF001640."
            )
            click("Back to list")
            wait("1 referral")
        browser.close()
    return timings
