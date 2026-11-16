"""Unit tests of the conflict-detection rules, with no database.

The service is built with in-memory fakes that satisfy the repository protocols. This
is possible because ``AppointmentService`` receives its collaborators through the
constructor.
"""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.errors import (
    AppointmentConflictError,
    ConflictError,
    NotFoundError,
    ValidationRuleError,
)
from app.models import Appointment, Customer, Resource, Service
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate
from app.services.appointment_service import AppointmentService

NINE = datetime(2030, 1, 7, 9, 0, tzinfo=UTC)


class FakeAppointments:
    def __init__(self):
        self.rows: dict[int, Appointment] = {}
        self.commits = 0
        self.rollbacks = 0

    def get(self, record_id):
        return self.rows.get(record_id)

    def find_overlapping(self, resource_id, start, end, exclude_id=None):
        return [
            a
            for a in self.rows.values()
            if a.resource_id == resource_id
            and a.status == "confirmed"
            and a.start_time < end
            and a.end_time > start
            and a.id != exclude_id
        ]

    def search(self, **filters):
        return list(self.rows.values())

    def save(self, record):
        if record.id is None:
            record.id = len(self.rows) + 1
        self.rows[record.id] = record
        return record

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class FakeLookup:
    def __init__(self, *records):
        self.records = {r.id: r for r in records}

    def get(self, record_id):
        return self.records.get(record_id)

    get_for_update = get


@pytest.fixture
def store():
    return FakeAppointments()


@pytest.fixture
def service(store):
    customers = FakeLookup(Customer(id=1, name="Ana", email="ana@example.com"))
    services = FakeLookup(
        Service(id=1, name="Haircut", duration_minutes=30, active=True),
        Service(id=2, name="Colour", duration_minutes=90, active=True),
        Service(id=3, name="Retired", duration_minutes=30, active=False),
    )
    resources = FakeLookup(
        Resource(id=1, name="Room A", active=True),
        Resource(id=2, name="Room B", active=True),
    )
    return AppointmentService(store, customers, services, resources)


def book(service, start=NINE, resource_id=1, service_id=1, customer_id=1):
    return service.create(
        AppointmentCreate(
            customer_id=customer_id, service_id=service_id, resource_id=resource_id, start_time=start
        ),
        created_by=1,
    )


def test_end_time_is_start_plus_service_duration(service):
    appointment = book(service, service_id=2)
    assert appointment.end_time == NINE + timedelta(minutes=90)
    assert appointment.status == "confirmed"


def test_start_time_is_normalised_to_utc(service):
    madrid = datetime(2030, 1, 7, 10, 0, tzinfo=timezone(timedelta(hours=1)))
    assert book(service, start=madrid).start_time == NINE
    assert book(service, start=madrid, resource_id=2).start_time.utcoffset() == timedelta(0)


def test_overlapping_booking_on_same_resource_is_rejected(service, store):
    book(service)
    with pytest.raises(AppointmentConflictError):
        book(service, start=NINE + timedelta(minutes=15))
    assert len(store.rows) == 1
    assert store.rollbacks == 1


def test_booking_fully_inside_another_is_rejected(service):
    book(service, service_id=2)  # 09:00-10:30
    with pytest.raises(AppointmentConflictError):
        book(service, start=NINE + timedelta(minutes=30))


def test_back_to_back_bookings_are_allowed(service):
    book(service)  # 09:00-09:30
    second = book(service, start=NINE + timedelta(minutes=30))
    assert second.start_time == NINE + timedelta(minutes=30)


def test_same_time_on_a_different_resource_is_allowed(service):
    book(service, resource_id=1)
    assert book(service, resource_id=2).resource_id == 2


def test_cancelled_appointment_frees_the_slot(service):
    first = book(service)
    service.cancel(first.id)
    assert book(service).status == "confirmed"


def test_modifying_without_moving_does_not_conflict_with_itself(service):
    appointment = book(service)
    changed = service.modify(appointment.id, AppointmentUpdate(start_time=NINE))
    assert changed.start_time == NINE


def test_shifting_an_appointment_into_its_own_old_interval_is_allowed(service):
    appointment = book(service, service_id=2)  # 09:00-10:30
    moved = service.modify(appointment.id, AppointmentUpdate(start_time=NINE + timedelta(minutes=30)))
    assert moved.end_time == NINE + timedelta(minutes=120)


def test_failed_modification_keeps_the_previous_state(service, store):
    book(service, start=NINE)
    other = book(service, start=NINE + timedelta(hours=2))
    with pytest.raises(AppointmentConflictError):
        service.modify(other.id, AppointmentUpdate(start_time=NINE))
    assert store.rows[other.id].start_time == NINE + timedelta(hours=2)


def test_unknown_customer_is_rejected(service):
    with pytest.raises(NotFoundError):
        book(service, customer_id=99)


def test_inactive_service_cannot_be_booked(service):
    with pytest.raises(ValidationRuleError):
        book(service, service_id=3)


def test_cancelled_appointment_cannot_be_modified_or_cancelled_again(service):
    appointment = book(service)
    service.cancel(appointment.id)
    with pytest.raises(ValidationRuleError):
        service.modify(appointment.id, AppointmentUpdate(start_time=NINE))
    with pytest.raises(ConflictError):
        service.cancel(appointment.id)


def test_search_rejects_inverted_date_range(service):
    with pytest.raises(ValidationRuleError):
        service.search(date_from=NINE, date_to=NINE - timedelta(days=1))
