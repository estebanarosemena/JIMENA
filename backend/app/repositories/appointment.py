from datetime import datetime

from sqlalchemy import select

from app.models import Appointment
from app.models.appointment import STATUS_CONFIRMED
from app.repositories.base import BaseRepository


class AppointmentRepository(BaseRepository[Appointment]):
    model = Appointment

    def find_overlapping(
        self,
        resource_id: int,
        start: datetime,
        end: datetime,
        exclude_id: int | None = None,
    ) -> list[Appointment]:
        """Confirmed appointments of `resource_id` that intersect `[start, end)`.

        Two half-open intervals intersect when each starts before the other ends, so
        an appointment ending exactly at `start` is not a conflict. `exclude_id`
        lets a modified appointment be compared with everything except itself (BR-05).
        """
        stmt = select(Appointment).where(
            Appointment.resource_id == resource_id,
            Appointment.status == STATUS_CONFIRMED,
            Appointment.start_time < end,
            Appointment.end_time > start,
        )
        if exclude_id is not None:
            stmt = stmt.where(Appointment.id != exclude_id)
        return list(self.session.scalars(stmt))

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
        """Appointments starting in `[date_from, date_to)`, optionally filtered (FR-09)."""
        stmt = select(Appointment).order_by(Appointment.start_time, Appointment.id)
        if date_from is not None:
            stmt = stmt.where(Appointment.start_time >= date_from)
        if date_to is not None:
            stmt = stmt.where(Appointment.start_time < date_to)
        if customer_id is not None:
            stmt = stmt.where(Appointment.customer_id == customer_id)
        if resource_id is not None:
            stmt = stmt.where(Appointment.resource_id == resource_id)
        if status is not None:
            stmt = stmt.where(Appointment.status == status)
        return list(self.session.scalars(stmt.limit(limit).offset(offset)))

    def exists_for(
        self,
        *,
        customer_id: int | None = None,
        service_id: int | None = None,
        resource_id: int | None = None,
    ) -> bool:
        """True when any appointment, whatever its status, references the given record."""
        stmt = select(Appointment.id).limit(1)
        if customer_id is not None:
            stmt = stmt.where(Appointment.customer_id == customer_id)
        if service_id is not None:
            stmt = stmt.where(Appointment.service_id == service_id)
        if resource_id is not None:
            stmt = stmt.where(Appointment.resource_id == resource_id)
        return self.session.scalars(stmt).first() is not None
