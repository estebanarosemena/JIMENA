"""Business rules for appointments: BR-01 to BR-07 and BR-10.

This class contains the conflict-detection algorithm. It knows nothing about HTTP and
nothing about SQL: it receives its collaborators through the constructor (dependency
injection) and talks to them through the protocols in `app.repositories.interfaces`.
"""

from datetime import UTC, datetime, timedelta

from app.errors import (
    AppointmentConflictError,
    ConflictError,
    DomainError,
    NotFoundError,
    ValidationRuleError,
)
from app.models import Appointment, Customer, Resource, Service
from app.models.appointment import STATUS_CANCELLED, STATUS_CONFIRMED
from app.repositories.interfaces import (
    AppointmentStore,
    CustomerReader,
    ResourceLocker,
    ServiceReader,
)
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate


class AppointmentService:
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

    # ------------------------------------------------------------------ create
    def create(self, data: AppointmentCreate, created_by: int) -> Appointment:
        try:
            self._existing(self.customers.get(data.customer_id), "Customer", data.customer_id)
            service = self._existing(self.services.get(data.service_id), "Service", data.service_id)
            if not service.active:
                raise ValidationRuleError("The selected service is no longer offered.")
            # Locking the resource row serialises concurrent bookings of the same resource.
            resource = self._existing(
                self.resources.get_for_update(data.resource_id), "Resource", data.resource_id
            )
            if not resource.active:
                raise ValidationRuleError("The selected resource is not available for booking.")

            start = _to_utc(data.start_time)
            end = start + timedelta(minutes=service.duration_minutes)
            self._ensure_available(resource.id, start, end)

            appointment = Appointment(
                customer_id=data.customer_id,
                service_id=data.service_id,
                resource_id=resource.id,
                created_by=created_by,
                start_time=start,
                end_time=end,
                status=STATUS_CONFIRMED,
            )
            # The database exclusion constraint is the last line of defence: if two
            # requests slip past the check above, one of them fails here (BR-04).
            self.appointments.save(appointment)
            self.appointments.commit()
            return appointment
        except DomainError:
            self.appointments.rollback()
            raise

    # ------------------------------------------------------------------ modify
    def modify(self, appointment_id: int, data: AppointmentUpdate) -> Appointment:
        try:
            appointment = self._get(appointment_id)
            if appointment.status == STATUS_CANCELLED:
                raise ValidationRuleError("A cancelled appointment cannot be modified.")

            changes = data.model_dump(exclude_none=True)
            customer_id = changes.get("customer_id", appointment.customer_id)
            service_id = changes.get("service_id", appointment.service_id)
            resource_id = changes.get("resource_id", appointment.resource_id)
            start = _to_utc(changes["start_time"]) if "start_time" in changes else appointment.start_time

            self._existing(self.customers.get(customer_id), "Customer", customer_id)
            service = self._existing(self.services.get(service_id), "Service", service_id)
            if service_id != appointment.service_id and not service.active:
                raise ValidationRuleError("The selected service is no longer offered.")
            resource = self._existing(
                self.resources.get_for_update(resource_id), "Resource", resource_id
            )
            if resource_id != appointment.resource_id and not resource.active:
                raise ValidationRuleError("The selected resource is not available for booking.")

            # The length is recalculated only when the start or the service changes, so
            # an appointment keeps its original length if the service is edited later.
            if start != appointment.start_time or service_id != appointment.service_id:
                end = start + timedelta(minutes=service.duration_minutes)
            else:
                end = appointment.end_time

            interval_changed = (start, end, resource_id) != (
                appointment.start_time,
                appointment.end_time,
                appointment.resource_id,
            )
            if interval_changed:
                # BR-05: the appointment being modified is excluded from the comparison.
                self._ensure_available(resource_id, start, end, exclude_id=appointment.id)

            appointment.customer_id = customer_id
            appointment.service_id = service_id
            appointment.resource_id = resource_id
            appointment.start_time = start
            appointment.end_time = end
            self.appointments.save(appointment)
            self.appointments.commit()
            return appointment
        except DomainError:
            self.appointments.rollback()
            raise

    # ------------------------------------------------------------------ cancel
    def cancel(self, appointment_id: int) -> Appointment:
        try:
            appointment = self._get(appointment_id)
            if appointment.status == STATUS_CANCELLED:
                raise ConflictError("The appointment is already cancelled.")
            # BR-06: a cancelled appointment no longer blocks the resource, because
            # find_overlapping and the exclusion constraint only consider confirmed ones.
            appointment.status = STATUS_CANCELLED
            self.appointments.save(appointment)
            self.appointments.commit()
            return appointment
        except DomainError:
            self.appointments.rollback()
            raise

    # ------------------------------------------------------------- read / search
    def get(self, appointment_id: int) -> Appointment:
        return self._get(appointment_id)

    def search(
        self,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        customer_id: int | None = None,
        resource_id: int | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Appointment]:
        if date_from and date_to and date_to <= date_from:
            raise ValidationRuleError("The end of the date range must be after its start.")
        return self.appointments.search(
            date_from=date_from,
            date_to=date_to,
            customer_id=customer_id,
            resource_id=resource_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    # ----------------------------------------------------------------- helpers
    def _ensure_available(
        self, resource_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> None:
        if self.appointments.find_overlapping(resource_id, start, end, exclude_id):
            raise AppointmentConflictError(
                "The resource is already booked during the selected time. Choose another time."
            )

    def _get(self, appointment_id: int) -> Appointment:
        return self._existing(self.appointments.get(appointment_id), "Appointment", appointment_id)

    @staticmethod
    def _existing[T: (Customer, Service, Resource, Appointment)](
        record: T | None, label: str, record_id: int
    ) -> T:
        if record is None:
            raise NotFoundError(f"{label} {record_id} does not exist.")
        return record


def _to_utc(value: datetime) -> datetime:
    """BR-10: every instant is stored in UTC, whatever offset the client used."""
    return value.astimezone(UTC)
