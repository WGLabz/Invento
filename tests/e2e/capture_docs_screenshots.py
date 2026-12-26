"""Capture desktop and mobile Playwright screenshots for Read the Docs.

Run against a running local stack (./invento.sh dev):
    python tests/e2e/capture_docs_screenshots.py
"""

import json
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_UI = "http://127.0.0.1:5173"
BASE_API = "http://127.0.0.1:8000"
OUT_DIR = Path(__file__).resolve().parents[2] / "docs" / "assets" / "screenshots"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    comp_id = None
    proj_id = None
    try:
        comps = json.loads(urllib.request.urlopen(f"{BASE_API}/api/v1/components?page_size=1").read())
        if comps.get("items"):
            comp_id = comps["items"][0]["component_id"]
        projs = json.loads(urllib.request.urlopen(f"{BASE_API}/api/v1/projects?page_size=1").read())
        if projs.get("items"):
            proj_id = projs["items"][0]["project_id"]
    except Exception as exc:
        print(f"Warning: could not fetch sample IDs from API: {exc}")

    shots = [
        ("desktop_dashboard", "/", 1440, 900),
        ("desktop_components", "/components", 1440, 900),
        ("desktop_boxes", "/boxes", 1440, 900),
        ("desktop_box_labels", "/boxes/labels", 1440, 900),
        ("desktop_orders", "/orders", 1440, 900),
        ("desktop_projects", "/projects", 1440, 900),
        ("desktop_settings", "/settings", 1440, 900),
        ("mobile_dashboard", "/", 390, 844),
        ("mobile_components", "/components", 390, 844),
    ]
    if comp_id:
        shots.append(("desktop_component_detail", f"/components/{comp_id}", 1440, 900))
    if proj_id:
        shots.append(("desktop_project_detail", f"/projects/{proj_id}", 1440, 900))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, route, w, h in shots:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(f"{BASE_UI}{route}", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(400)
            out_path = OUT_DIR / f"{name}.png"
            page.screenshot(path=str(out_path), full_page=False)
            print(f"Saved {out_path}")
            page.close()
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
