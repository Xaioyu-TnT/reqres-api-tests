"""UI 冒烟测试公共 fixture：Playwright + 本机 Edge/Chrome（或 CI Chromium）。

环境变量：
    UI_BASE_URL  被测页面，默认 https://www.saucedemo.com
    UI_CHANNEL   浏览器通道：msedge（本地默认）/ chrome / chromium（CI）
    UI_HEADLESS  1 无头（默认）/ 0 有头
"""
import os

import pytest
from playwright.sync_api import expect, sync_playwright

BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com").rstrip("/")
CHANNEL = os.getenv("UI_CHANNEL", "msedge")
HEADLESS = os.getenv("UI_HEADLESS", "1") != "0"


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    kwargs = {"headless": HEADLESS}
    if CHANNEL and CHANNEL != "chromium":
        kwargs["channel"] = CHANNEL
    browser = playwright_instance.chromium.launch(**kwargs)
    yield browser
    browser.close()


@pytest.fixture()
def page(browser):
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(15000)
    # 公共演示站偶尔会 ERR_CONNECTION_RESET；导航最多重试 3 次，避免把外部抖动当用例失败
    last_error = None
    for _ in range(3):
        try:
            page.goto(BASE_URL + "/", wait_until="domcontentloaded", timeout=45000)
            break
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            page.wait_for_timeout(1500)
    else:
        raise last_error
    yield page
    context.close()


@pytest.fixture()
def logged_in_page(page):
    page.locator("#user-name").fill("standard_user")
    page.locator("#password").fill("secret_sauce")
    page.locator("#login-button").click()
    expect(page.locator(".title")).to_have_text("Products")
    return page
