"""Optional Chromium keyboard check. Run test.mjs --keyboard with Python Playwright."""

import os
import sys

from playwright.sync_api import expect, sync_playwright

steps = [
    ("Space", "Xanh dương", "rgb(59, 130, 246)"),
    ("Enter", "Đỏ", "rgb(239, 68, 68)"),
    ("Space", "Xanh ngọc", "rgb(16, 185, 129)"),
]

with sync_playwright() as driver:
    browser = driver.chromium.launch(
        executable_path=os.environ.get("CHROME"),
        args=["--enable-blink-features=ComputedAccessibilityInfo"],
    )
    page = browser.new_page()
    page.goto(sys.argv[1])
    expect(page.locator("#root")).to_have_attribute("data-result", "passed", timeout=15000)

    # Reopen the editor after the stale-selection control to start with fresh state.
    page.locator("input").press("Escape")
    page.get_by_text("Tạo mới", exact=True).click()
    preview = page.locator("span").filter(has_text="Tên category")

    def check_preview(color):
        expect(preview).to_have_css("background-color", color, timeout=1000)

    for key, name, color in steps:
        page.keyboard.press("Tab")
        button = page.get_by_role("button", name=name, exact=True)
        expect(button).to_be_focused()
        page.keyboard.press(key)
        expect(button).to_be_focused()
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(page.locator('[aria-pressed="true"]')).to_have_count(1)
        check_preview(color)

    # Simulate a preview stuck on red after switching to emerald.
    preview.evaluate("el => el.style.backgroundColor = '#ef4444'")
    expect(preview).to_have_css("background-color", steps[1][2])
    try:
        check_preview(steps[2][2])
    except AssertionError:
        pass
    else:
        raise AssertionError("Accepted a stale preview")
    browser.close()
