"""Settings shared by every test.

Unit tests never open a connection. Integration and system tests use the
database given by TEST_DATABASE_URL (an empty PostgreSQL 16 database).
"""

import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/jimena_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-long-enough-0123456789")
