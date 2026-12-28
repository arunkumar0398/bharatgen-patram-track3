"""Offline browser integration test (run with Playwright and installed Chrome)."""
import csv
import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / "evidence/v7/cases.csv").open(newline="") as f:
        records = list(csv.DictReader(f))
    structured = {r["case_id"]: r for r in records if r["method"] == "structured"}
    baseline = {r["case_id"]: r for r in records if r["method"] == "single_strong"}
    filters = {
        "All V7 cases": 60,
        "Clean false alarms": 13,
        "Prompt injections": 5,
        "Baseline silent errors": 32,
        "Inference failures": 1,
        "Structured accepts": 11,
    }
    errors = []
    requests = []
    chrome = os.environ.get("CHROME_BIN") or shutil.which("google-chrome") or shutil.which("chromium")
    assert chrome, "Set CHROME_BIN to an installed Chromium browser"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(viewport={"width": 1365, "height": 900}, accept_downloads=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.route("http://**/*", lambda route: route.abort())
        page.route("https://**/*", lambda route: route.abort())
        page.goto((ROOT / "results/explorer.html").as_uri())
        assert "11/24 clean cases" in page.locator("#summary").inner_text()
        for group, count in filters.items():
            page.select_option("#filter", label=group)
            assert page.locator("#pick option").count() == count, group
        page.select_option("#filter", label="All V7 cases")
        for layout in ("0", "1", "2", "3"):
            page.select_option("#layout", value=layout)
            assert page.locator("#pick option").count() == 15
        page.select_option("#layout", value="")
        cases = page.locator("#pick option").all_text_contents()
        visited = set()
        for i, option in enumerate(cases):
            cid = option.split(" · ")[1]
            visited.add(cid)
            page.select_option("#pick", index=i)
            view = page.locator("#view")
            assert "Expected " + structured[cid]["expected_route"] in view.inner_text()
            assert "Structured · " + structured[cid]["actual_route"] in view.inner_text()
            assert "Strong single · " + baseline[cid]["actual_route"] in view.inner_text()
            page.wait_for_function("Array.from(document.querySelectorAll('#view img')).every(i=>i.naturalWidth>0)")
            assert view.locator("img").count() == (1 if structured[cid]["scenario"] in ("missing", "injection_total") else 2), cid
        assert visited == set(structured)
        assert page.locator("#next").is_disabled()
        page.click("#prev")
        assert page.locator("#pick").evaluate("(e)=>e.selectedIndex") == 58
        page.select_option("#pick", index=0)
        assert page.locator("#prev").is_disabled()
        page.locator("#view button").first.click()
        assert page.locator("#zoom").is_visible()
        page.keyboard.press("Escape")
        assert not page.locator("#zoom").is_visible()
        details = page.get_by_text("Recorded evidence and raw calls", exact=True).first
        details.click()
        assert details.locator("..").locator("pre").is_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as info:
            page.click("#download")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "audit.csv"
            info.value.save_as(target)
            assert target.read_bytes() == (ROOT / "results/audit_v7/case_audit.csv").read_bytes()
        assert not errors, errors
        assert not any(r.startswith(("http://", "https://")) for r in requests), requests
        browser.close()
    print("PASS: all 60 case views, 6 filters, 4 layouts, routes, images, navigation, zoom, raw details, mobile width, CSV bytes and offline requests")


if __name__ == "__main__":
    main()
