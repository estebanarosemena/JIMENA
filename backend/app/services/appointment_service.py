"""Business rules of appointments (UC-03 create, UC-04 modify, UC-05 cancel).

The comments refer to the business rules of Section 3.5. This module knows
nothing about HTTP or SQL: it receives its collaborators through the
constructor (Dependency Injection) and raises domain errors.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from app.errors import AppointmentConflictError, NotFoundError, ValidationRuleError
from app.models import STATUS_CANCELLED, STATUS_CONFIRMED, Appointment, Resource, Service
from app.repositories.interfaces import (
    AppointmentFilter,
    AppointmentStore,
    CustomerReader,
    ResourceLocker,
    ServiceReader,
)
from app.schemas.appointment import AppointmentCreate, AppointmentSearch, AppointmentUpdate


def _to_utc(value: datetime) -> datetime:
    """Convert an aware date-time to UTC (BR-10)."""
    if value.tzinfo is None:
        raise ValidationRuleError("Date-times must include a UTC offset.")
    return value.astimezone(timezone.utc)


class AppointmentService:
    """Creates, modifies and cancels appointments."""

    def __init__(
        self,
        appointments: AppointmentStore,
        customers: CustomerReader,
        services: ServiceReader,
        resources: ResourceLocker,
    ) -> None:
        self.appointments = appointments
        self.customers = customers
        self.services = services
        self.resources = resources

    # ------------------------------------------------------------------ queries

    def get(self, appointment_id: int) -> Appointment:
        """Return one appointment or raise NotFoundError."""
        return self._existing(
            self.appointments.get(appointment_id), "Appointment", appointment_id
        )

    def search(self, criteria: AppointmentSearch) -> list[Appointment]:
        """Appointments matching the filters (FR-09, FR-11)."""
        return self.appointments.search(AppointmentFilter(**criteria.model_dump()))

    # ------------------------------------------------------------------ commands

    def create(self, data: AppointmentCreate, created_by: int) -> Appointment:
        """Book an appointment if every rule holds (UC-03)."""
        with self._transaction():
            self._existing(self.customers.get(data.customer_id), "Customer", data.customer_id)
            service = self._active_service(data.service_id)
            # Locking the resource row serialises concurrent bookings of the same resource.
            resource = self._locked_active_resource(data.resource_id)
            start = _to_utc(data.start_time)
            end = start + timedelta(minutes=service.duration_minutes)
            self._ensure_available(resource.id, start, end)
            appointment = Appointment(
                customer_id=data.customer_id,
                service_id=service.id,
                resource_id=resource.id,
                created_by=created_by,
                start_time=start,
                end_time=end,
                status=STATUS_CONFIRMED,
            )
            # The database exclusion constraint is the last line of defence: if two
            # requests slip past the check above, one of them fails here (BR-04).
            self.appointments.save(appointment)
        return appointment

    def modify(self, appointment_id: int, data: AppointmentUpdate) -> Appointment:
        """Change customer, service, resource or start of an appointment (UC-04)."""
        with self._transaction():
            appointment = self._confirmed(appointment_id)
            if data.customer_id is not None:
                self._existing(self.customers.get(data.customer_id), "Customer", data.customer_id)
                appointment.customer_id = data.customer_id
            service = self._service_for(appointment, data.service_id)
            resource = self._resource_for(appointment, data.resource_id)
            start = appointment.start_time if data.start_time is None else _to_utc(data.start_time)
            # The end only changes when the start or the service changes, so an edit
            # of a service's duration does not alter bookings already made.
            if start != appointment.start_time or service.id != appointment.service_id:
                appointment.end_time = start + timedelta(minutes=service.duration_minutes)
            appointment.start_time = start
            appointment.service_id = service.id
            appointment.resource_id = resource.id
            # BR-05: compare with every other appointment, never with itself.
            self._ensure_available(
                resource.id, appointment.start_time, appointment.end_time, appointment.id
            )
            self.appointments.save(appointment)
        return appointment

    def cancel(self, appointment_id: int) -> Appointment:
        """Cancel an appointment; its slot becomes free again (UC-05, BR-06)."""
        with self._transaction():
            appointment = self._confirmed(appointment_id)
            appointment.status = STATUS_CANCELLED
            self.appointments.save(appointment)
        return appointment

    # ------------------------------------------------------------------ helpers

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        """Commit if the block succeeds; otherwise roll back and re-raise (NFR-REL-01)."""
        try:
            yield
            self.appointments.commit()
        except Exception:
            self.appointments.rollback()
            raise

    def _confirmed(self, appointment_id: int) -> Appointment:
        """The appointment, which must exist and not be cancelled."""
        appointment = self.get(appointment_id)
        if appointment.status == STATUS_CANCELLED:
            raise ValidationRuleError("A cancelled appointment cannot be changed.")
        return appointment

    def _active_service(self, service_id: int) -> Service:
        """A service that exists and is still offered (BR-02)."""
        service = self._existing(self.services.get(service_id), "Service", service_id)
        if not service.active:
            raise ValidationRuleError("The selected service is no longer offered.")
        return service

    def _locked_active_resource(self, resource_id: int) -> Resource:
        """A resource that exists and is active, locked until the transaction ends."""
        resource = self._existing(
            self.resources.get_for_update(resource_id), "Resource", resource_id
        )
        if not resource.active:
            raise ValidationRuleError("The selected resource is not available for booking.")
        return resource

    def _service_for(self, appointment: Appointment, new_id: int | None) -> Service:
        """The new service if it changes, otherwise the current one (may be inactive)."""
        if new_id is None or new_id == appointment.service_id:
            return self._existing(
                self.services.get(appointment.service_id), "Service", appointment.service_id
            )
        return self._active_service(new_id)

    def _resource_for(self, appointment: Appointment, new_id: int | None) -> Resource:
        """The new resource if it changes, otherwise the current one; locked either way."""
        if new_id is None or new_id == appointment.resource_id:
            return self._existing(
                self.resources.get_for_update(appointment.resource_id),
                "Resource",
                appointment.resource_id,
            )
        return self._locked_active_resource(new_id)

    def _ensure_available(
        self, resource_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> None:
        """Raise AppointmentConflictError if the interval is taken (BR-04)."""
        if self.appointments.find_overlapping(resource_id, start, end, exclude_id):
            raise AppointmentConflictError(
                "The selected time overlaps another confirmed appointment."
            )

    @staticmethod
    def _existing(record, label: str, record_id: int):
        """Return the record or raise NotFoundError (BR-01, BR-02)."""
        if record is None:
            raise NotFoundError(f"{label} {record_id} does not exist.")
        return record
