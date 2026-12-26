"""Playwright E2E smoke test verifying all Invento routes and UI consistency.

Run against a running local dev stack (./invento.sh dev):
    python tests/e2e/smoke.py
"""

import json
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE_UI = "http://localhost:5173"
BASE_API = "http://127.0.0.1:8000"


def main() -> int:
    proj_data = json.loads(urllib.request.urlopen(f"{BASE_API}/api/v1/projects?page_size=25").read())
    proj_id = proj_data["items"][0]["project_id"]

    routes = [
        "/",
        "/components",
        "/components/52",
        "/categories",
        "/boxes",
        "/projects",
        f"/projects/{proj_id}",
        "/vendors",
        "/orders",
        "/purchaseorder",
        "/settings",
    ]

    failures: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for route in routes:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"{BASE_UI}{route}", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(400)

            res = page.evaluate(
                r"""() => {
                    const h1 = document.querySelector('h1');
                    const h1Size = h1 ? getComputedStyle(h1).fontSize : null;
                    const shad = [...document.querySelectorAll('.v-card')]
                        .filter(c => getComputedStyle(c).boxShadow !== 'none').length;
                    const upper = [...document.querySelectorAll('button, .v-btn')]
                        .filter(b => getComputedStyle(b).textTransform === 'uppercase'
                                     && b.innerText.trim().length > 1).length;
                    const brkImg = [...document.querySelectorAll('img')]
                        .filter(i => i.naturalWidth === 0).length;
                    const rawHtml = /<[a-z]+[^>]*>/.test(
                        document.querySelector('.v-main')?.innerText || ''
                    );
                    const ovfX = document.documentElement.scrollWidth > window.innerWidth;
                    return { h1Size, shad, upper, brkImg, rawHtml, ovfX };
                }"""
            )
            if (
                res["h1Size"] != "22px"
                or res["shad"] > 0
                or res["upper"] > 0
                or res["brkImg"] > 0
                or res["rawHtml"]
                or res["ovfX"]
            ):
                failures.append(f"{route}: {res}")
            page.close()
        browser.close()

    if failures:
        print("E2E SMOKE FAILURES:")
        for line in failures:
            print(" ", line)
        return 1

    print(f"E2E smoke OK: {len(routes)} routes passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
