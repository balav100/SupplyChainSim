"""Verify UI simulation, exported scenarios, validation and mobile layout."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--chromium")
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--ignore-https-errors", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1080}, ignore_https_errors=args.ignore_https_errors)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        page.get_by_role("button", name="Run simulation").click()
        page.get_by_role("heading", name="Policy comparison").wait_for()
        assert page.get_by_role("heading", name="Lowest unit cost").is_visible()
        page.evaluate("document.fonts.ready")
        if args.captures:
            args.captures.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=args.captures / "workspace.png")
        page.get_by_role("button", name="Fastest recovery").click()
        assert page.get_by_text("Fastest recovery · median shortage path").is_visible()
        with page.expect_download() as export:
            page.get_by_role("button", name="Export comparison").click()
        assert export.value.suggested_filename == "supplychainsim-results.json"
        default = page.request.get(args.url + "/api/sample").json()["scenario"]
        page.locator("input[type=file]").set_input_files({
            "name": "scenario.json", "mimeType": "application/json", "buffer": json.dumps({**default, "budget": 3000}).encode(),
        })
        assert page.get_by_role("spinbutton", name="Spend cap").input_value() == "3000"
        page.get_by_role("spinbutton", name="Spend cap").fill("-1")
        page.get_by_role("button", name="Run simulation").click()
        page.get_by_role("alert").wait_for()
        page.get_by_role("link", name="Overview").click()
        page.get_by_role("heading", name="Plan around a broken supply lane.").wait_for()
        if args.captures:
            page.screenshot(path=args.captures / "overview.png")
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("link", name="Open simulator").click()
        page.get_by_role("heading", name="Disruption simulator.").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if args.captures:
            page.screenshot(path=args.captures / "mobile.png")
        assert not errors, errors
        browser.close()
    print("Desktop and mobile workflows passed.")


if __name__ == "__main__":
    main()
