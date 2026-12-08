"""UI system test (ST-06): a receptionist's day in the browser.

Needs the backend on :8000 and the built frontend on :4173 (npx vite preview),
plus an administrator admin / admin12345 (python -m app.bootstrap).
Run with:  pytest frontend/e2e/test_ui_flow.py   (pip install pytest-playwright)
Screenshots are written to docs/testing/screenshots/.
"""

from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright

UI = "http://localhost:4173"
API = "http://localhost:8000/api"
SHOTS = Path(__file__).resolve().parents[2] / "docs" / "testing" / "screenshots"


def prepare_catalogue() -> None:
    """Service and resource are created through the API (the UI has no resource screen yet)."""
    token = httpx.post(f"{API}/auth/login", json={"username": "admin", "password": "admin12345"})
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    httpx.post(f"{API}/services", json={"name": "Haircut", "duration_minutes": 30}, headers=headers)
    httpx.post(f"{API}/resources", json={"name": "Chair 1"}, headers=headers)


def test_book_and_double_book_through_the_ui():
    prepare_catalogue()
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        page = p.chromium.launch().new_page(viewport={"width": 1100, "height": 650})
        page.goto(UI)
        page.get_by_label("Username").fill("admin")
        page.get_by_label("Password").fill("admin12345")
        page.get_by_role("button", name="Log in").click()
        expect(page.get_by_text("admin (admin)")).to_be_visible()

        page.get_by_role("button", name="Customers").click()
        page.get_by_placeholder("Name", exact=True).fill("Carlos Ruiz")
        page.get_by_placeholder("Phone", exact=True).fill("+34 600 111 222")
        page.get_by_role("button", name="Add customer").click()
        expect(page.get_by_role("cell", name="Carlos Ruiz")).to_be_visible()

        page.get_by_role("button", name="Agenda").click()
        page.locator("input[type=date]").fill("2027-03-01")
        selects = page.locator("form select")
        selects.nth(0).select_option(label="Carlos Ruiz")
        selects.nth(1).select_option(label="Haircut")
        selects.nth(2).select_option(label="Chair 1")
        page.locator("input[type=time]").fill("10:00")
        page.get_by_role("button", name="Book").click()
        expect(page.get_by_role("cell", name="confirmed")).to_be_visible()
        page.screenshot(path=SHOTS / "ui-booking-created.png")

        page.locator("input[type=time]").fill("10:15")
        page.get_by_role("button", name="Book").click()
        expect(page.get_by_role("alert")).to_contain_text("overlaps another confirmed appointment")
        page.screenshot(path=SHOTS / "ui-double-booking-refused.png")
