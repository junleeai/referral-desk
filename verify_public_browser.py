"""Measure the local public server in three independent browser contexts."""

from pathlib import Path
import csv
import os
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
from urllib.request import build_opener, ProxyHandler

from playwright.sync_api import sync_playwright
from dashboard_browser import check_layout

ROOT = Path(__file__).resolve().parent


def run():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="chrome", args=["--disable-background-networking"]
        )
        contexts = [
            browser.new_context(viewport={"width": 1500, "height": 920})
            for _ in range(3)
        ]
        errors = []
        pages = []
        for ctx in contexts:
            ctx.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if route.request.url.startswith(url + "/")
                    else route.abort()
                ),
            )
            p = ctx.new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.set_default_timeout(20000)
            pages.append(p)
        env = {
            "PATH": os.environ["PATH"],
            "HOME": tmp,
            "PYTHONDONTWRITEBYTECODE": "1",
            "LANG": "en_US.UTF-8",
        }
        start = time.perf_counter()
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "public_app.py",
                "--server.headless=true",
                "--server.address=127.0.0.1",
                f"--server.port={port}",
                "--server.fileWatcherType=none",
            ],
            cwd=ROOT,
            env=env,
        )
        rss = []
        done = threading.Event()

        def sample():
            while not done.is_set():
                s = subprocess.run(
                    ["ps", "-o", "rss=", "-p", str(proc.pid)],
                    capture_output=True,
                    text=True,
                )
                if s.stdout.strip().isdigit():
                    rss.append(int(s.stdout) / 1024)
                done.wait(0.2)

        monitor = threading.Thread(target=sample, daemon=True)
        monitor.start()
        try:
            client = build_opener(ProxyHandler({}))
            for _ in range(250):
                try:
                    with client.open(url + "/_stcore/health", timeout=1) as resp:
                        if resp.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Demo startup timeout")
            print(f"Health ready {time.perf_counter() - start:.2f} s")
            a, b, c = pages

            def ready(page):
                page.locator(".js-plotly-plot").nth(1).wait_for()
                page.locator(".rd-card b").first.wait_for()

            def click(page, label):
                page.get_by_role("button", name=label, exact=True).first.click()

            def download(page):
                with page.expect_download() as save:
                    click(page, "Download CSV")
                with save.value.path().open(encoding="utf-8-sig") as file:
                    return list(csv.DictReader(file))

            a.goto(url)
            ready(a)
            print(
                f"First two plots from server launch {time.perf_counter() - start:.2f} s, sampled peak {max(rss):.1f} MiB"
            )
            for p in (b, c):
                p.goto(url, wait_until="domcontentloaded")
            for p in (b, c):
                ready(p)
            click(a, "Clinic Operations")
            click(b, "Workflow Evaluation")
            click(c, "Explore referrals")
            a.get_by_text("Age of pending referrals", exact=True).wait_for()
            a.wait_for_timeout(600)
            bar = a.locator(".js-plotly-plot").first.locator(".point path").nth(3)
            bar.scroll_into_view_if_needed()
            box = bar.bounding_box()
            a.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            a.locator(".rd-card").first.get_by_text("2,764", exact=True).wait_for()
            b.bring_to_front()
            b.get_by_role("combobox").first.click()
            b.get_by_role("option", name="Outage", exact=True).click()
            b.get_by_text("75.00%", exact=True).first.wait_for()
            c.bring_to_front()
            c.get_by_role("combobox").first.click()
            c.get_by_role("option", name="Clinic A", exact=True).click()
            c.get_by_text("18,112 referrals", exact=False).first.wait_for()
            for page, col, choice, total in [
                (a, "Clinic", "Clinic D", 7005),
                (b, "Scenario", "Outage", 90),
                (c, "Clinic", "Clinic A", 18112),
            ]:
                rows = download(page)
                assert len(rows) == total and all(r[col] == choice for r in rows)
                assert not page.locator("textarea,input[type=file],form").count()
                assert not page.locator('[data-testid="stException"]').count()
            click(a, "Executive Overview")
            a.locator(".rd-card").first.get_by_text("7,005", exact=True).wait_for()
            click(a, "Reset filters")
            a.locator(".rd-card").first.get_by_text("50,000", exact=True).wait_for()
            click(a, "Explore referrals")
            a.get_by_text("50,000 referrals", exact=False).first.wait_for()
            click(a, "Executive Overview")
            a.locator(".rd-card").first.get_by_text("50,000", exact=True).wait_for()
            assert not a.get_by_role("button", name="Remove Clinic D").count()
            b.get_by_text("75.00%", exact=True).first.wait_for()
            c.get_by_text("18,112 referrals", exact=False).first.wait_for()
            for width, height in [(1500, 920), (834, 1112), (390, 844)]:
                for p in pages:
                    p.set_viewport_size(dict(width=width, height=height))
                a.wait_for_timeout(750)
                for p in pages:
                    check_layout(p)
            assert not errors, errors
            print(
                f"PASS · Chrome {browser.version}, 3 isolated sessions, 3 downloads, peak sampled server RSS {max(rss):.1f} MiB"
            )
        finally:
            done.set()
            monitor.join(timeout=3)
            proc.terminate()
            proc.wait(timeout=20)
            browser.close()


if __name__ == "__main__":
    run()
