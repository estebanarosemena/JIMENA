"""Shared test configuration.

Unit tests need nothing. Integration tests need an empty PostgreSQL database whose URL
is given in ``TEST_DATABASE_URL``; they are skipped when it is not set. The schema is
created by running the real Alembic migrations, so the migrations are tested too.
"""

import os

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

# Settings must be in the environment before the application modules are imported.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL or "postgresql+psycopg://unused@localhost/unused"
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ["BCRYPT_ROUNDS"] = "4"  # fast hashing in tests only


def pytest_collection_modifyitems(config, items):
    if TEST_DATABASE_URL:
        return
    skip = pytest.mark.skip(reason="TEST_DATABASE_URL is not set")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def migrated_database():
    from alembic import command
    from alembic.config import Config

    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield
    command.downgrade(config, "base")


@pytest.fixture
def db_session(migrated_database):
    from sqlalchemy import text

    from app.core.database import get_engine, get_sessionmaker

    with get_engine().begin() as connection:
        connection.execute(
            text("TRUNCATE appointments, customers, services, resources, users RESTART IDENTITY CASCADE")
        )
    session = get_sessionmaker()()
    yield session
    session.close()


@pytest.fixture
def client(db_session):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
