"""The migration and the ORM models describe the same schema, and the database itself
enforces the integrity rules (NFR-DAT-01 to NFR-DAT-03)."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

pytestmark = pytest.mark.integration


def test_orm_models_match_the_migrated_tables(db_session):
    from app.core.database import get_engine
    from app.models import Base

    inspector = inspect(get_engine())
    assert set(inspector.get_table_names()) - {"alembic_version"} == set(Base.metadata.tables)
    for name, table in Base.metadata.tables.items():
        database_columns = {column["name"] for column in inspector.get_columns(name)}
        assert database_columns == {column.name for column in table.columns}, name


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO services (name, duration_minutes) VALUES ('Bad', 0)",
        "INSERT INTO customers (name) VALUES ('No contact')",
        "INSERT INTO users (username, email, password_hash, role) VALUES ('a','a@x.io','h','root')",
    ],
)
def test_check_constraints_reject_invalid_rows(db_session, statement):
    with pytest.raises(IntegrityError):
        db_session.execute(text(statement))
    db_session.rollback()


def test_appointment_must_reference_existing_records_and_have_a_valid_interval(db_session):
    with pytest.raises(IntegrityError):
        db_session.execute(
            text(
                "INSERT INTO appointments (customer_id, service_id, resource_id, created_by, start_time, end_time) "
                "VALUES (1, 1, 1, 1, now(), now() + interval '1 hour')"
            )
        )
    db_session.rollback()


def test_interval_check_and_restrict_policy(db_session):
    from tests.integration.test_concurrency import seed

    user_id, customer_id, service_id, resource_id = seed(db_session)
    insert = text(
        "INSERT INTO appointments (customer_id, service_id, resource_id, created_by, start_time, end_time) "
        "VALUES (:c, :s, :r, :u, :start, :end)"
    )
    params = dict(c=customer_id, s=service_id, r=resource_id, u=user_id)
    for start, end in [("2030-01-07T10:00Z", "2030-01-07T09:00Z"), ("2030-01-07T10:00Z", "2030-01-07T10:00Z")]:
        with pytest.raises(IntegrityError):
            db_session.execute(insert, {**params, "start": start, "end": end})
        db_session.rollback()
    db_session.execute(insert, {**params, "start": "2030-01-07T10:00Z", "end": "2030-01-07T10:30Z"})
    db_session.commit()
    with pytest.raises(IntegrityError):  # ON DELETE RESTRICT
        db_session.execute(text("DELETE FROM customers WHERE id = :id"), {"id": customer_id})
    db_session.rollback()
