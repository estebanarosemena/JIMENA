"""Queries on the appointments table."""

from datetime import datetime

from sqlalchemy import exists, select

from app.models import STATUS_CONFIRMED, Appointment
from app.repositories.base import BaseRepository
from app.repositories.interfaces import AppointmentFilter


class AppointmentRepository(BaseRepository[Appointment]):
    """Reads and writes appointments."""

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

    def search(self, criteria: AppointmentFilter, limit: int = 200) -> list[Appointment]:
        """Appointments filtered by any combination of criteria (FR-09, FR-11)."""
        filters = [
            (criteria.date_from, lambda v: Appointment.end_time > v),
            (criteria.date_to, lambda v: Appointment.start_time < v),
            (criteria.customer_id, lambda v: Appointment.customer_id == v),
            (criteria.resource_id, lambda v: Appointment.resource_id == v),
            (criteria.status, lambda v: Appointment.status == v),
        ]
        stmt = select(Appointment).order_by(Appointment.start_time).limit(limit)
        for value, condition in filters:
            if value is not None:
                stmt = stmt.where(condition(value))
        return list(self.session.scalars(stmt))

    def exists_for(self, column_name: str, record_id: int) -> bool:
        """True if any appointment references the record through `column_name`."""
        column = getattr(Appointment, column_name)
        return bool(self.session.scalar(select(exists().where(column == record_id))))
