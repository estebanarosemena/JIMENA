"""Concurrent bookings of one slot (NFR-REL-02).

Each thread uses its own database session, as two simultaneous HTTP requests
would. The test is repeated with the application barriers switched off to
show that the database constraint alone still prevents double booking.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

from sqlalchemy import func, select

from app.core.database import get_session_factory
from app.errors import AppointmentConflictError
from app.models import Appointment, Customer, Resource, Service, User
from app.repositories.appointment import AppointmentRepository
from app.repositories.customer import CustomerRepository
from app.repositories.resource import ResourceRepository
from app.repositories.service import ServiceRepository
from app.schemas.appointment import AppointmentCreate
from app.services.appointment_service import AppointmentService

REQUESTS = 10
START = datetime(2027, 1, 7, 9, 0, tzinfo=timezone.utc)


def seed() -> dict:
    with get_session_factory()() as session:
        user = User(username="u", email="u@example.com", password_hash="x", role="staff")
        customer = Customer(name="Ana", email="ana@example.com")
        service = Service(name="Cut", duration_minutes=30, active=True)
        resource = Resource(name="Chair", active=True)
        session.add_all([user, customer, service, resource])
        session.commit()
        return {
            "user": user.id,
            "body": AppointmentCreate(
                customer_id=customer.id,
                service_id=service.id,
                resource_id=resource.id,
                start_time=START,
            ),
        }


def build_service(session, bypass_checks: bool) -> AppointmentService:
    service = AppointmentService(
        AppointmentRepository(session),
        CustomerRepository(session),
        ServiceRepository(session),
        ResourceRepository(session),
    )
    if bypass_checks:
        # Experiment of Section 4.5: no row lock and no application overlap check.
        service.resources.get_for_update = service.resources.get
        service._ensure_available = lambda *args, **kwargs: None  # pylint: disable=protected-access
    return service


def fire_simultaneous_requests(bypass_checks: bool) -> list[str]:
    data = seed()
    barrier = Barrier(REQUESTS)

    def one_request(_):
        with get_session_factory()() as session:
            service = build_service(session, bypass_checks)
            barrier.wait()
            try:
                service.create(data["body"], created_by=data["user"])
                return "created"
            except AppointmentConflictError:
                return "conflict"

    with ThreadPoolExecutor(max_workers=REQUESTS) as pool:
        return list(pool.map(one_request, range(REQUESTS)))


def stored_appointments() -> int:
    with get_session_factory()() as session:
        return session.scalar(select(func.count()).select_from(Appointment))


def test_ten_simultaneous_requests_create_exactly_one_appointment():
    outcomes = fire_simultaneous_requests(bypass_checks=False)
    assert outcomes.count("created") == 1
    assert outcomes.count("conflict") == REQUESTS - 1
    assert stored_appointments() == 1


def test_database_rejects_overlap_even_when_service_checks_are_bypassed():
    outcomes = fire_simultaneous_requests(bypass_checks=True)
    assert outcomes.count("created") == 1
    assert outcomes.count("conflict") == REQUESTS - 1
    assert stored_appointments() == 1
