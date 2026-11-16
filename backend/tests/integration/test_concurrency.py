"""NFR-REL-02: simultaneous bookings of the same slot never produce two confirmed
appointments. Each thread uses its own database session, exactly like separate HTTP
requests would."""

import threading
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

pytestmark = pytest.mark.integration

START = datetime(2030, 1, 7, 9, 0, tzinfo=UTC)


def seed(db_session):
    from app.models import Customer, Resource, Service, User

    user = User(username="u", email="u@example.com", password_hash="x", role="staff")
    customer = Customer(name="Ana", email="ana@example.com")
    service = Service(name="Haircut", duration_minutes=30, active=True)
    resource = Resource(name="Room A", active=True)
    db_session.add_all([user, customer, service, resource])
    db_session.commit()
    return user.id, customer.id, service.id, resource.id


def test_parallel_requests_for_the_same_slot_yield_exactly_one_booking(db_session):
    from app.core.database import get_sessionmaker
    from app.errors import AppointmentConflictError
    from app.repositories import (
        AppointmentRepository,
        CustomerRepository,
        ResourceRepository,
        ServiceRepository,
    )
    from app.schemas.appointment import AppointmentCreate
    from app.services.appointment_service import AppointmentService

    user_id, customer_id, service_id, resource_id = seed(db_session)
    workers = 10
    barrier = threading.Barrier(workers)
    outcomes: list[str] = []
    lock = threading.Lock()

    def attempt():
        with get_sessionmaker()() as session:
            service = AppointmentService(
                AppointmentRepository(session),
                CustomerRepository(session),
                ServiceRepository(session),
                ResourceRepository(session),
            )
            data = AppointmentCreate(
                customer_id=customer_id, service_id=service_id, resource_id=resource_id, start_time=START
            )
            barrier.wait()
            try:
                service.create(data, created_by=user_id)
                result = "booked"
            except AppointmentConflictError:
                result = "conflict"
            with lock:
                outcomes.append(result)

    threads = [threading.Thread(target=attempt) for _ in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["booked"] + ["conflict"] * (workers - 1)
    count = db_session.execute(text("SELECT count(*) FROM appointments WHERE status = 'confirmed'")).scalar()
    assert count == 1


def test_database_rejects_overlap_even_when_the_service_layer_is_bypassed(db_session):
    user_id, customer_id, service_id, resource_id = seed(db_session)
    insert = text(
        "INSERT INTO appointments (customer_id, service_id, resource_id, created_by, start_time, end_time) "
        "VALUES (:c, :s, :r, :u, :start, :end)"
    )
    params = dict(c=customer_id, s=service_id, r=resource_id, u=user_id)
    db_session.execute(insert, {**params, "start": "2030-01-07T09:00Z", "end": "2030-01-07T09:30Z"})
    db_session.commit()
    with pytest.raises(IntegrityError) as error:
        db_session.execute(insert, {**params, "start": "2030-01-07T09:29Z", "end": "2030-01-07T10:00Z"})
    assert error.value.orig.sqlstate == "23P01"  # exclusion_violation
    db_session.rollback()
    # Adjacent intervals are fine because the range is half-open.
    db_session.execute(insert, {**params, "start": "2030-01-07T09:30Z", "end": "2030-01-07T10:00Z"})
    db_session.commit()
