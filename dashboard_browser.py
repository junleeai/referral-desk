"""Loopback Chrome exercise of the real Streamlit UI in a disposable app copy."""

import csv
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
import time
from playwright.sync_api import sync_playwright
from dashboards import VIEWS
from scale_demo import copy_app, server


def check_layout(page):
    problems = page.evaluate("""() => {
      const bad=[], main=document.querySelector('[data-testid="stMain"]')
      if(main.scrollWidth>main.clientWidth+1 || document.body.scrollWidth>innerWidth) bad.push("page overflow")
      for (const e of document.querySelectorAll('.rd-card,.rd-title,.rd-table,.rd-head,.rd-note,.rd-table td, [data-testid="stMain"] button')){
        if (e.scrollWidth>e.clientWidth+2 && e.clientWidth) bad.push('clipped '+e.innerText)
      }
      for(const chart of main.querySelectorAll('.js-plotly-plot')){
        const box=chart.getBoundingClientRect()
        const labels=[...chart.querySelectorAll('.bartext,.xtick text,.ytick text,.legendtext')].map(e=>[e,e.getBoundingClientRect()])
        labels.forEach(([e,r],i)=>{
          if (r.x<box.x-2||r.right>box.right+2||r.y<box.y-2||r.bottom>box.bottom+2) bad.push("outside "+e.textContent)
          if(parseFloat(getComputedStyle(e).fontSize)<11)bad.push("tiny "+e.textContent)
          for(const [f,s] of labels.slice(i+1)){
            if(Math.min(r.right,s.right)>Math.max(r.left,s.left)+1 && Math.min(r.bottom,s.bottom)>Math.max(r.top,s.top)+1) bad.push('overlap '+e.textContent+' / '+f.textContent)
          }
        })
      }
      return bad
    }""")
    assert not problems, problems


def exercise(port, folder):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="chrome", args=["--disable-background-networking"]
        )
        page = browser.new_page(
            viewport={"width": 1500, "height": 920}, device_scale_factor=2
        )
        page.set_default_timeout(12000)
        url = f"http://127.0.0.1:{port}"
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.url.startswith(url + "/")
                else route.abort()
            ),
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)

        def click(label):
            page.get_by_role("button", name=label, exact=True).first.click()

        def view(name):
            click(name)
            page.locator(".rd-head").get_by_text(name, exact=True).wait_for()
            page.locator(".js-plotly-plot .bartext").first.wait_for()
            page.wait_for_timeout(650)

        def download():
            with page.expect_download() as save:
                click("Download CSV")
            with save.value.path().open(encoding="utf-8-sig") as file:
                return list(csv.DictReader(file))

        print("Chrome", browser.version, flush=True)
        for name, slug in zip(VIEWS, ["executive", "operations", "evaluation"]):
            view(name)
            main = page.locator('[data-testid="stMain"]')
            for size, width, height in [
                ("desktop", 1500, 920),
                ("tablet", 834, 1112),
                ("mobile", 390, 844),
            ]:
                page.set_viewport_size(dict(width=width, height=height))
                page.mouse.move(1, 1)
                page.wait_for_timeout(650)
                assert page.locator(".js-plotly-plot").count() == 2
                assert not page.locator('[data-testid="stException"]').count()
                print(
                    slug,
                    size,
                    main.evaluate("e=>[e.clientWidth,e.scrollHeight]"),
                    flush=True,
                )
                check_layout(page)
                if folder:
                    height = main.evaluate("e=>e.scrollHeight")
                    page.set_viewport_size(dict(width=width, height=height))
                    page.wait_for_timeout(500)
                    main.evaluate("e=>e.scrollTop=0")
                    check_layout(page)
                    page.screenshot(
                        path=folder / f"{slug}-{size}.png",
                        scale="device" if size == "desktop" else "css",
                    )
            page.set_viewport_size(dict(width=1500, height=920))
            page.wait_for_timeout(550)
            if not page.get_by_role(
                "button", name="Executive Overview", exact=True
            ).is_visible():
                page.locator('[data-testid="stExpandSidebarButton"] button').click()
        page.get_by_role("combobox").first.click()
        page.get_by_role("option", name="Outage", exact=True).click()
        page.get_by_text("75.00%", exact=True).first.wait_for()
        rows = download()
        assert len(rows) == 90 and {r["Scenario"] for r in rows} == {"Outage"}
        click("Reset filters")
        page.get_by_text("+3.57 pp", exact=True).wait_for()
        page.get_by_text("Compare matching rules").click()
        page.get_by_text("Weighted", exact=True).wait_for()
        view("Clinic Operations")
        bar = page.locator(".js-plotly-plot").first.locator(".point path").nth(3)
        # Plotly routes pointer events through a transparent interaction surface.
        bar.scroll_into_view_if_needed()
        box = bar.bounding_box()
        xy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(*xy)
        page.locator(".hoverlayer .hovertext").first.wait_for()
        page.mouse.click(*xy)

        page.locator(".rd-card").first.get_by_text("2,764", exact=True).wait_for()
        view("Executive Overview")
        page.locator(".rd-card").first.get_by_text("7,005", exact=True).wait_for()
        page.get_by_role("combobox").nth(1).click()
        page.get_by_role("option", name="Cardiology", exact=True).click()
        page.keyboard.press("Escape")
        page.wait_for_timeout(800)
        rows = download()
        assert (
            rows
            and len(rows) < 7005
            and all(
                r["Clinic"] == "Clinic D" and r["Specialty"] == "Cardiology"
                for r in rows
            )
        )
        assert page.locator(".rd-card b").first.inner_text() == f"{len(rows):,}"
        click("Reset filters")
        page.locator(".rd-card").first.get_by_text("50,000", exact=True).wait_for()
        click("Referral worklist")
        page.get_by_text("Open details", exact=True).first.wait_for()
        assert not errors, errors
        print(
            "PASS · responsive charts, navigation, hover, clinic cross-filter, scenario, resets and downloads"
        )
        browser.close()


def run(folder=None):
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        copy_app(Path(tmp))
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        env = os.environ.copy()
        for key in ("DATABASE_URL", "TEST_POSTGRES"):
            env.pop(key, None)
        proc = subprocess.Popen(server(port), cwd=tmp, env=env)
        try:
            for _ in range(150):
                with socket.socket() as client:
                    if not client.connect_ex(("127.0.0.1", port)):
                        break
                time.sleep(0.1)
            exercise(port, folder)
        finally:
            proc.terminate()
            proc.wait(timeout=20)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    run(parser.parse_args().screenshots)
