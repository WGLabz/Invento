"""Playwright E2E regression checks for Invento UI UX upgrades."""

import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("INVENTO_UI_URL", "http://127.0.0.1:5173")
ROUTES = [
    "/",
    "/components",
    "/categories",
    "/boxes",
    "/projects",
    "/vendors",
    "/orders",
    "/purchaseorder",
    "/settings",
]


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on(
            "console",
            lambda m: errors.append(f"console.{m.type}: {m.text}")
            if m.type == "error"
            else None,
        )

        # 1. Components split pane, sorting, bulk bar, searchable dropdowns
        page.goto(f"{BASE}/components", wait_until="networkidle", timeout=20000)
        page.wait_for_timeout(400)
        assert page.locator(".v-select:not(.v-autocomplete)").count() == 0
        assert page.locator("table tbody tr").count() > 0

        # Centered topbar search
        bar = page.evaluate(
            """() => {
              const r = document.querySelector('.cmd-trigger').getBoundingClientRect();
              return Math.abs((r.left + r.width / 2) - window.innerWidth / 2);
            }"""
        )
        assert bar < 2, f"topbar search off-center by {bar}px"

        # Split pane open -> ArrowDown -> Escape
        page.locator("table tbody tr").first.click()
        page.wait_for_timeout(400)
        assert page.locator(".comp-inspector").is_visible()
        btn_heights = page.evaluate(
            """() => [...document.querySelectorAll('.inspector-action-btn, .inspector-icon-btn')]
              .map(el => Math.round(el.getBoundingClientRect().height))"""
        )
        assert len(set(btn_heights)) == 1, f"mismatched inspector button heights: {btn_heights}"
        first_title = page.locator(".inspector-title").inner_text()
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(350)
        if page.locator("table tbody tr").count() > 1:
            assert page.locator(".inspector-title").inner_text() != first_title
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert not page.locator(".comp-inspector").is_visible()

        # Bulk select bar appears and clears
        page.locator("table tbody tr").first.locator("input[type='checkbox']").click(force=True)
        page.wait_for_timeout(150)
        assert page.locator(".bulk-bar").is_visible()
        page.locator(".bulk-bar button", has_text="Clear").click()
        page.wait_for_timeout(150)
        assert not page.locator(".bulk-bar").is_visible()

        # 2. Orders status menu + detail dialog searchable autocomplete
        page.goto(f"{BASE}/orders", wait_until="networkidle", timeout=20000)
        page.wait_for_timeout(400)
        if page.locator(".status-menu-trigger").count() > 0:
            page.locator(".status-menu-trigger").first.click()
            page.wait_for_timeout(200)
            items = page.locator(".v-list-item-title").all_inner_texts()
            for expected in ("Pending", "Delivered", "Cancelled"):
                assert expected in items, f"missing status option {expected}"
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
            page.locator("table tbody tr").first.click()
            page.wait_for_timeout(400)
            assert page.locator(".v-dialog .v-autocomplete").count() >= 1
            page.keyboard.press("Escape")

        # 2b. Edit dialogs open in edit mode (not "Add New")
        for route, btn_sel, expected in (
            ("/vendors", ".vendor-card button[title='Edit']", "Edit Vendor"),
            ("/boxes", ".box-card button[title='Edit']", "Edit"),
            ("/categories", "table tbody tr button[title='Edit']", "Edit"),
        ):
            page.goto(f"{BASE}{route}", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(300)
            if page.locator(btn_sel).count() > 0:
                page.locator(btn_sel).first.click()
                page.wait_for_timeout(300)
                dlg_text = page.locator(".v-dialog").inner_text()
                assert expected in dlg_text, f"{route}: expected '{expected}' in dialog, got: {dlg_text[:80]}"
                page.keyboard.press("Escape")
                page.wait_for_timeout(150)

        # 3. Dark mode persistence & route overflow/theme checks
        page.goto(f"{BASE}/settings", wait_until="networkidle", timeout=20000)
        page.wait_for_timeout(200)
        page.locator(".v-switch").first.locator("input").click(force=True)
        page.wait_for_timeout(200)
        assert page.evaluate("() => localStorage.getItem('darkMode')") == "true"

        for route in ROUTES:
            page.goto(f"{BASE}{route}", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(250)
            check = page.evaluate(
                """() => ({
                  overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
                  vselect: document.querySelectorAll('.v-select:not(.v-autocomplete)').length,
                  dark: document.querySelector('.v-application').className.includes('v-theme--dark'),
                })"""
            )
            assert not check["overflow"], f"{route}: horizontal overflow in dark mode"
            assert check["vselect"] == 0, f"{route}: found non-searchable v-select"
            assert check["dark"], f"{route}: dark mode did not persist"

        assert not errors, f"console/page errors: {errors}"
        print(f"UI E2E smoke passed across {len(ROUTES)} routes (0 errors).")
        browser.close()


if __name__ == "__main__":
    run()
