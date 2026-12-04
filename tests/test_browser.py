import pytest
import threading

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

import database
import app as app_module


@pytest.fixture
def browser_server(tmp_path, monkeypatch):
    test_database = tmp_path / "browser_test.db"

    monkeypatch.setattr(database, "DATABASE_NAME", str(test_database))
    monkeypatch.setattr(
        app_module,
        "get_db_connection",
        database.get_db_connection
    )

    database.init_db()

    server = make_server("127.0.0.1", 5001, app_module.app)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()

    yield "http://127.0.0.1:5001"

    server.shutdown()
    thread.join()


def test_blogspace_browser(browser_server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(f"{browser_server}/register")

        page.locator('input[name="username"]').fill("browseruser")
        page.locator('input[name="password"]').fill("BrowserPassword123!")
        page.locator('button[type="submit"]').click()

        page.goto(f"{browser_server}/login")

        page.locator('input[name="username"]').fill("browseruser")
        page.locator('input[name="password"]').fill("BrowserPassword123!")
        page.locator('button[type="submit"]').click()

        page.wait_for_url("**/dashboard")

        assert page.get_by_role("heading", name="BlogSpace").is_visible()

        page.goto(f"{browser_server}/create-post")

        page.locator('input[name="title"]').fill("Playwright Browser Test")
        page.locator('textarea[name="body"]').fill(
            "Created using automated browser testing."
        )
        page.locator('button[type="submit"]').click()

        page.wait_for_url("**/dashboard")

        assert page.get_by_text("Playwright Browser Test").is_visible()

        browser.close()
