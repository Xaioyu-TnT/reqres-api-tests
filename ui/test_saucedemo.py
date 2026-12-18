"""SauceDemo UI 冒烟：登录/错误提示/加购/排序/退出。

只读 + 本地购物车操作，不创建账号、不改业务数据；SauceDemo 是公开演示站点，
外部可用性/改版可能影响结果，失败时先看页面是否可访问。
"""
import re

import pytest
from playwright.sync_api import expect


@pytest.mark.ui
@pytest.mark.smoke
def test_login_success_shows_products(page):
    page.locator("#user-name").fill("standard_user")
    page.locator("#password").fill("secret_sauce")
    page.locator("#login-button").click()
    expect(page).to_have_url(re.compile(r"/inventory\.html"))
    expect(page.locator(".title")).to_have_text("Products")
    expect(page.locator(".inventory_item")).to_have_count(6)


@pytest.mark.ui
@pytest.mark.negative
def test_locked_user_is_rejected(page):
    page.locator("#user-name").fill("locked_out_user")
    page.locator("#password").fill("secret_sauce")
    page.locator("#login-button").click()
    expect(page.locator("[data-test='error']")).to_contain_text("locked out")


@pytest.mark.ui
@pytest.mark.negative
def test_wrong_password_is_rejected(page):
    page.locator("#user-name").fill("standard_user")
    page.locator("#password").fill("wrong_password")
    page.locator("#login-button").click()
    expect(page.locator("[data-test='error']")).to_contain_text(
        "Username and password do not match"
    )


@pytest.mark.ui
@pytest.mark.smoke
def test_add_to_cart_updates_badge_and_cart(logged_in_page):
    page = logged_in_page
    first_item = page.locator(".inventory_item").first
    name = first_item.locator(".inventory_item_name").inner_text().strip()
    first_item.locator("button").click()
    expect(page.locator(".shopping_cart_badge")).to_have_text("1")
    page.locator(".shopping_cart_link").click()
    expect(page).to_have_url(re.compile(r"/cart\.html"))
    expect(page.locator(".cart_item")).to_have_count(1)
    expect(page.locator(".inventory_item_name")).to_have_text(name)


@pytest.mark.ui
def test_sort_price_low_to_high(logged_in_page):
    page = logged_in_page
    page.locator("[data-test='product-sort-container']").select_option("lohi")
    prices = page.locator(".inventory_item_price")
    expect(prices).to_have_count(6)
    values = [float(p.replace("$", "")) for p in prices.all_inner_texts()]
    assert values == sorted(values), f"价格未升序：{values}"


@pytest.mark.ui
def test_logout_returns_to_login(logged_in_page):
    page = logged_in_page
    page.locator("#react-burger-menu-btn").click()
    page.locator("#logout_sidebar_link").click()
    expect(page).to_have_url(re.compile(r"/$"))
    expect(page.locator("#login-button")).to_be_visible()
