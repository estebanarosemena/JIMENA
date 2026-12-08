"""Unit tests of AppointmentService. No database: collaborators are in-memory fakes."""

from datetime import datetime, timedelta, timezone

import pytest

from app.errors import AppointmentConflictError, NotFoundError, ValidationRuleError
from app.models import STATUS_CANCELLED, STATUS_CONFIRMED, Customer, Resource, Service
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate
from app.services.appointment_service import AppointmentService

UTC = timezone.utc
NINE = datetime(2027, 1, 7, 9, 0, tzinfo=UTC)


class FakeLookup:
    """Customer, service or resource reader backed by a dict."""

    def __init__(self, *records):
        self.records = {r.id: r for r in records}

    def get(self, record_id):
        return self.records.get(record_id)

    get_for_update = get


class FakeAppointmentStore:
    """In-memory AppointmentStore with the same overlap rule as the SQL query."""

    def __init__(self):
        self.rows = {}
        self.committed = 0
        self.rolled_back = 0

    def get(self, record_id):
        return self.rows.get(record_id)

    def save(self, record):
        if record.id is None:
            record.id = len(self.rows) + 1
        self.rows[record.id] = record
        return record

    def find_overlapping(self, resource_id, start, end, exclude_id=None):
        return [
            a
            for a in self.rows.values()
            if a.resource_id == resource_id
            and a.status == STATUS_CONFIRMED
            and a.start_time < end
            and a.end_time > start
            and a.id != exclude_id
        ]

    def search(self, *_args, **_kwargs):
        return list(self.rows.values())

    def commit(self):
        self.committed += 1

    def rollback(self):
        self.rolled_back += 1


@pytest.fixture(name="store")
def fixture_store():
    return FakeAppointmentStore()


@pytest.fixture(name="service")
def fixture_service(store):
    return AppointmentService(
        appointments=store,
        customers=FakeLookup(Customer(id=1, name="Ana", email="ana@example.com")),
        services=FakeLookup(
            Service(id=1, name="Cut", duration_minutes=30, active=True),
            Service(id=2, name="Colour", duration_minutes=90, active=True),
            Service(id=3, name="Old", duration_minutes=30, active=False),
        ),
        resources=FakeLookup(
            Resource(id=1, name="Chair 1", active=True),
            Resource(id=2, name="Chair 2", active=True),
            Resource(id=3, name="Closed room", active=False),
        ),
    )


def booking(start=NINE, service_id=1, resource_id=1, customer_id=1):
    return AppointmentCreate(
        customer_id=customer_id, service_id=service_id, resource_id=resource_id, start_time=start
    )


def test_end_time_is_start_plus_service_duration(service):
    appointment = service.create(booking(service_id=2), created_by=1)
    assert appointment.end_time - appointment.start_time == timedelta(minutes=90)
    assert appointment.status == STATUS_CONFIRMED


def test_unknown_customer_is_rejected(service):
    with pytest.raises(NotFoundError):
        service.create(booking(customer_id=99), created_by=1)


def test_unknown_service_is_rejected(service):
    with pytest.raises(NotFoundError):
        service.create(booking(service_id=99), created_by=1)


def test_unknown_resource_is_rejected(service):
    with pytest.raises(NotFoundError):
        service.create(booking(resource_id=99), created_by=1)


def test_overlapping_booking_on_same_resource_is_rejected(service):
    service.create(booking(), created_by=1)
    with pytest.raises(AppointmentConflictError):
        service.create(booking(start=NINE + timedelta(minutes=15)), created_by=1)


def test_back_to_back_bookings_are_allowed(service):
    service.create(booking(), created_by=1)
    second = service.create(booking(start=NINE + timedelta(minutes=30)), created_by=1)
    assert second.start_time == NINE + timedelta(minutes=30)


def test_same_time_on_another_resource_is_allowed(service):
    service.create(booking(resource_id=1), created_by=1)
    other = service.create(booking(resource_id=2), created_by=1)
    assert other.resource_id == 2


def test_cancelled_slot_can_be_booked_again(service):
    first = service.create(booking(), created_by=1)
    service.cancel(first.id)
    assert first.status == STATUS_CANCELLED
    again = service.create(booking(), created_by=1)
    assert again.status == STATUS_CONFIRMED


def test_inactive_service_cannot_be_booked(service):
    with pytest.raises(ValidationRuleError):
        service.create(booking(service_id=3), created_by=1)


def test_inactive_resource_cannot_be_booked(service):
    with pytest.raises(ValidationRuleError):
        service.create(booking(resource_id=3), created_by=1)


def test_start_time_is_normalised_to_utc(service):
    madrid_winter = timezone(timedelta(hours=1))
    appointment = service.create(
        booking(start=datetime(2027, 1, 7, 10, 0, tzinfo=madrid_winter)), created_by=1
    )
    assert appointment.start_time == NINE
    assert appointment.start_time.utcoffset() == timedelta(0)


def test_modification_does_not_conflict_with_itself(service):
    appointment = service.create(booking(), created_by=1)
    moved = service.modify(
        appointment.id, AppointmentUpdate(start_time=NINE + timedelta(minutes=15))
    )
    assert moved.start_time == NINE + timedelta(minutes=15)
    assert moved.end_time == NINE + timedelta(minutes=45)


def test_modification_into_a_taken_slot_is_rejected(service):
    service.create(booking(), created_by=1)
    later = service.create(booking(start=NINE + timedelta(hours=1)), created_by=1)
    with pytest.raises(AppointmentConflictError):
        service.modify(later.id, AppointmentUpdate(start_time=NINE + timedelta(minutes=10)))


def test_failed_booking_rolls_back_and_saves_nothing(service, store):
    service.create(booking(), created_by=1)
    with pytest.raises(AppointmentConflictError):
        service.create(booking(), created_by=1)
    assert len(store.rows) == 1
    assert store.rolled_back == 1
