"""Fixtures for tests that use a real PostgreSQL database.

The real migration is applied to an empty database once per session, so the
migration itself is tested. Every test starts from empty tables.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import get_engine, get_session_factory
from app.main import app
from app.models import User
from app.core.security import hash_password

BACKEND = Path(__file__).resolve().parents[2]
TABLES = "appointments, customers, services, resources, users"


def migrate_empty_database() -> None:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    migrate_empty_database()
    yield
    get_engine().dispose()


@pytest.fixture(autouse=True)
def empty_tables(migrated_database):  # pylint: disable=unused-argument
    with get_engine().begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))


@pytest.fixture(name="session")
def fixture_session():
    with get_session_factory()() as session:
        yield session


@pytest.fixture(name="client")
def fixture_client():
    return TestClient(app)


def create_user(username: str, role: str, password: str = "password123") -> int:
    with get_session_factory()() as session:
        user = User(
            username=username,
            email=f"{username}@example.com",
            password_hash=hash_password(password),
            role=role,
        )
        session.add(user)
        session.commit()
        return user.id


def auth_header(client: TestClient, username: str, password: str = "password123") -> dict:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(name="admin")
def fixture_admin(client):
    create_user("admin", "admin")
    return auth_header(client, "admin")


@pytest.fixture(name="staff")
def fixture_staff(client):
    create_user("staff", "staff")
    return auth_header(client, "staff")


@pytest.fixture(name="catalogue")
def fixture_catalogue(client, admin):
    """One customer, one 30-minute service and two resources, created through the API."""
    customer = client.post(
        "/api/customers", json={"name": "Ana", "email": "ana@example.com"}, headers=admin
    ).json()
    service = client.post(
        "/api/services", json={"name": "Haircut", "duration_minutes": 30}, headers=admin
    ).json()
    chair1 = client.post("/api/resources", json={"name": "Chair 1"}, headers=admin).json()
    chair2 = client.post("/api/resources", json={"name": "Chair 2"}, headers=admin).json()
    return {
        "customer_id": customer["id"],
        "service_id": service["id"],
        "resource_id": chair1["id"],
        "other_resource_id": chair2["id"],
    }
