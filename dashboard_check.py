"""Generate and exercise a self-contained management prototype from the baseline CSV."""

import csv
import json
from time import perf_counter
from playwright.sync_api import sync_playwright, expect
from pipeline import ROOT


def dashboard(folder):
    start = perf_counter()
    keys = "clinic specialty created_date age_band week_start pending scheduled completed cancelled overdue today flagged documents duplicates missing_id missing_code contacts age_days".split()
    with (folder / "operations.csv").open(newline="", encoding="utf-8") as file:
        data = [
            [row[k] if i < 5 else int(row[k]) for i, k in enumerate(keys)]
            for row in csv.DictReader(file)
        ]
    template = (ROOT / "analytics/dashboard.html").read_text()
    encoded = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    expression = (
        encoded
        + ".map(row=>Object.fromEntries("
        + json.dumps(keys)
        + ".map((k,i)=>[k,row[i]])))"
    )
    page_path = folder / "dashboard.html"
    page_path.write_text(template.replace("__ROWS__", expression), encoding="utf-8")
    print("Prototype assembly seconds", round(perf_counter() - start, 4))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1360, "height": 920}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(page_path.as_uri())
        cards = page.locator("strong")
        for i, (name, values) in enumerate(
            [
                ("executive", ["50,000", "22,624", "24.94%", "16,913"]),
                ("operations", ["22,624", "16,913", "706", "18.4 d"]),
                ("quality", ["50,000", "9,292", "5,479", "1,174"]),
                ("clinics", ["50,000", "22,624", "16,913", "9,292"]),
            ]
        ):
            page.locator("nav button").nth(i).click()
            expect(cards).to_have_text(values)
            page.screenshot(path=folder / f"{name}.png", full_page=True)
        page.select_option("#clinic", "Clinic D")
        expect(cards).to_have_text(["7,005", "3,127", "2,703", "1,959"])
        page.select_option("#specialty", "Cardiology")
        day = max(r[2] for r in data if r[:2] == ["Clinic D", "Cardiology"])
        page.fill("#start", day)
        page.fill("#end", day)
        page.locator("h1").click()
        n = sum(r[:3] == ["Clinic D", "Cardiology", day] for r in data)
        expect(cards.first).to_have_text(str(n))
        page.fill("#end", "2026-09-01")
        page.locator("h1").click()
        expect(page.locator("section")).to_contain_text("No matching")
        page.get_by_text("Reset", exact=True).click()
        expect(cards.first).to_have_text("50,000")
        page.set_viewport_size({"width": 390, "height": 850})
        for i in range(4):
            page.locator("nav button").nth(i).click()
            if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                raise RuntimeError("Mobile overflow")
        if errors:
            raise RuntimeError(errors)
        print(
            "PASS Chrome",
            browser.version,
            "four dashboards, filters, empty range, reset and mobile width",
        )
        browser.close()
