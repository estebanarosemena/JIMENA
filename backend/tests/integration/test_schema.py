"""The migrated schema matches the models and enforces its constraints (NFR-DAT-01..03)."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.core.database import get_engine
from app.models import Base


def insert(sql: str) -> None:
    with get_engine().begin() as conn:
        conn.execute(text(sql))


@pytest.fixture(name="rows")
def fixture_rows():
    insert("INSERT INTO users (username, email, password_hash, role) VALUES ('u','u@x.com','h','staff')")
    insert("INSERT INTO customers (name, email) VALUES ('Ana', 'ana@x.com')")
    insert("INSERT INTO services (name, duration_minutes) VALUES ('Cut', 30)")
    insert("INSERT INTO resources (name) VALUES ('Chair')")


def appointment_sql(start: str, end: str, customer_id: int = 1) -> str:
    return (
        "INSERT INTO appointments (customer_id, service_id, resource_id, created_by, "
        f"start_time, end_time) VALUES ({customer_id}, 1, 1, 1, '{start}', '{end}')"
    )


def test_models_match_migrated_tables():
    inspector = inspect(get_engine())
    for table in Base.metadata.sorted_tables:
        migrated = {c["name"] for c in inspector.get_columns(table.name)}
        assert migrated == set(table.columns.keys()), table.name


def test_end_before_start_is_rejected(rows):  # pylint: disable=unused-argument
    with pytest.raises(IntegrityError, match="ck_appointments_interval"):
        insert(appointment_sql("2027-01-07 10:00+00", "2027-01-07 09:00+00"))


def test_service_duration_out_of_range_is_rejected():
    with pytest.raises(IntegrityError, match="ck_services_duration"):
        insert("INSERT INTO services (name, duration_minutes) VALUES ('Zero', 0)")


def test_customer_without_contact_is_rejected():
    with pytest.raises(IntegrityError, match="ck_customers_contact"):
        insert("INSERT INTO customers (name) VALUES ('Nobody')")


def test_appointment_for_missing_customer_is_rejected(rows):  # pylint: disable=unused-argument
    with pytest.raises(IntegrityError, match="foreign key"):
        insert(appointment_sql("2027-01-07 09:00+00", "2027-01-07 09:30+00", customer_id=99))


def test_referenced_customer_cannot_be_deleted(rows):  # pylint: disable=unused-argument
    insert(appointment_sql("2027-01-07 09:00+00", "2027-01-07 09:30+00"))
    with pytest.raises(IntegrityError, match="foreign key"):
        insert("DELETE FROM customers WHERE id = 1")
