import pytest
import re
from playwright.sync_api import Page, expect


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, playwright):
    return {"viewport": {"width":1500,"height":950}}


def test_example(page: Page) -> None:
    page.goto("http://127.0.0.1:8765/")
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="▶").click()
    page.get_by_role("button", name="Reset").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="▶").click()
    page.get_by_role("checkbox", name="Use Threads").check()
    page.get_by_role("button", name="Reset").click()
    page.get_by_role("button", name="▶").click()
