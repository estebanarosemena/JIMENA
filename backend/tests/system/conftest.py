"""System tests: the real server is started with Uvicorn and used over HTTP.

Nothing is replaced or imported from the application: the tests behave like
the React frontend, so they verify complete user flows end to end.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text

from app.core.database import get_engine
from tests.integration.conftest import migrate_empty_database

BACKEND = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("SYSTEM_TEST_PORT", "8765"))
BASE_URL = f"http://127.0.0.1:{PORT}"
ADMIN = {"username": "admin", "password": "admin-pass-123"}


@pytest.fixture(scope="session", name="server")
def fixture_server():
    migrate_empty_database()
    env = {
        **os.environ,
        "FIRST_ADMIN_USERNAME": ADMIN["username"],
        "FIRST_ADMIN_EMAIL": "admin@example.com",
        "FIRST_ADMIN_PASSWORD": ADMIN["password"],
    }
    with subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        cwd=BACKEND,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        try:
            for _ in range(50):
                try:
                    if httpx.get(f"{BASE_URL}/api/health").status_code == 200:
                        break
                except httpx.TransportError:
                    time.sleep(0.2)
            yield env
        finally:
            process.terminate()


@pytest.fixture(autouse=True, name="fresh_system")
def fixture_fresh_system(server):
    """Empty database with only the first administrator, as after installation."""
    with get_engine().begin() as conn:
        conn.execute(
            text("TRUNCATE appointments, customers, services, resources, users RESTART IDENTITY CASCADE")
        )
    subprocess.run(
        [sys.executable, "-m", "app.bootstrap"], cwd=BACKEND, env=server, check=True,
        capture_output=True,
    )


class Browser:
    """A logged-in user of the application, talking HTTP like the frontend."""

    def __init__(self, username: str, password: str) -> None:
        self.http = httpx.Client(base_url=BASE_URL)
        response = self.http.post(
            "/api/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 200, response.text
        self.http.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

    def get(self, url, **kw):
        return self.http.get(url, **kw)

    def post(self, url, **kw):
        return self.http.post(url, **kw)

    def patch(self, url, **kw):
        return self.http.patch(url, **kw)

    def delete(self, url, **kw):
        return self.http.delete(url, **kw)


@pytest.fixture(name="admin")
def fixture_admin():
    return Browser(**ADMIN)


@pytest.fixture(name="receptionist")
def fixture_receptionist(admin):
    admin.post(
        "/api/users",
        json={"username": "lucia", "email": "lucia@example.com", "password": "lucia-pass-1",
              "role": "staff"},
    )
    return Browser("lucia", "lucia-pass-1")
