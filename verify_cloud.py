"""Opt-in public demo regression. No developer profile, cookies or credentials."""

from time import perf_counter

from playwright.sync_api import sync_playwright, expect
from dashboard_browser import check_layout
from dashboards import export
from public_data import load_release

URL = "https://referral-desk.streamlit.app/"


def button(app, label):
    return app.get_by_role("button", name=label, exact=True).first


def navigate(app, name):
    button(app, name).click()
    expect(app.get_by_role("heading", name=name, exact=True)).to_be_visible()


def select(app, name):
    app.get_by_role("combobox").first.click()
    app.get_by_role("option", name=name, exact=True).click()
    app.page.keyboard.press("Escape")


def download(app, expected):
    with app.page.expect_download() as save:
        button(app, "Download CSV").click()
    assert save.value.path().read_bytes() == export(expected)
    print("Verified synthetic CSV rows", len(expected))


def layout(app):
    app.page.bring_to_front()
    app.page.wait_for_timeout(600)  # allow responsive Plotly transitions
    check_layout(app)
    assert not app.locator(
        'textarea,input[type=file],form,[data-testid="stException"]'
    ).count()


def run():
    snapshot = load_release("ReferralSnapshot.csv")
    trials = load_release("WorkflowRuns.csv")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        apps = []
        for i in range(3):
            context = browser.new_context(viewport={"width": 1500, "height": 920})
            assert not context.cookies()
            page = context.new_page()
            page.set_default_timeout(30000)
            start = perf_counter()
            page.goto(URL, wait_until="domcontentloaded")
            tag = page.locator('iframe[title="streamlitApp"]')
            tag.wait_for(timeout=90000)
            app = tag.element_handle().content_frame()
            app.locator(".js-plotly-plot").nth(1).wait_for(timeout=90000)
            app.get_by_text("50,000", exact=True).first.wait_for()
            print(
                f"Anonymous session {i + 1} to two charts and total {perf_counter() - start:.2f} s"
            )
            apps.append(app)
        a, b, c = apps
        navigate(a, "Clinic Operations")
        select(a, "Clinic D")
        a.get_by_text("2,764", exact=True).first.wait_for()
        navigate(b, "Workflow Evaluation")
        select(b, "Outage")
        b.get_by_text("20.78%", exact=True).first.wait_for()
        navigate(c, "Explore referrals")
        select(c, "Clinic A")
        c.get_by_text("18,112 referrals").first.wait_for()
        for app, rows in [
            (a, snapshot[snapshot.Clinic == "Clinic D"]),
            (b, trials[trials.Scenario == "Outage"]),
            (c, snapshot[snapshot.Clinic == "Clinic A"]),
        ]:
            download(app, rows)
        for width, height in [(1500, 920), (834, 1112), (390, 844)]:
            for app in apps:
                app.page.set_viewport_size({"width": width, "height": height})
                layout(app)
            print("Operations, evaluation and explorer passed", width)
        # On desktop Streamlit automatically restores the sidebar after resize.
        # Wait for the navigation target instead of clicking a transient toggle.
        a.page.bring_to_front()
        a.page.set_viewport_size({"width": 1500, "height": 920})
        navigate(a, "Executive Overview")
        a.get_by_text("7,005", exact=True).first.wait_for()
        download(a, snapshot[snapshot.Clinic == "Clinic D"])
        button(a, "Reset filters").click()
        a.get_by_text("50,000", exact=True).first.wait_for()
        navigate(a, "Explore referrals")
        a.get_by_text("50,000 referrals").first.wait_for()
        navigate(a, "Executive Overview")
        a.get_by_text("50,000", exact=True).first.wait_for()
        for width, height in [(1500, 920), (834, 1112), (390, 844)]:
            a.page.set_viewport_size({"width": width, "height": height})
            layout(a)
        b.get_by_text("20.78%", exact=True).first.wait_for()
        c.get_by_text("18,112 referrals").first.wait_for()
        button(b, "Reset filters").click()
        b.get_by_text("0.07%", exact=True).first.wait_for()
        button(c, "Reset filters").click()
        c.get_by_text("50,000 referrals").first.wait_for()
        print(
            "PASS · executive layouts, cross-view reset, isolated sessions and four downloads"
        )
        browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    run()
