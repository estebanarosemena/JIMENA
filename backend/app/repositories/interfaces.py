"""Contracts between the services and the repositories.

The SQL repositories satisfy these protocols without inheriting from anything,
and the unit tests satisfy them with in-memory fakes (Dependency Injection,
Section 4.3.4).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.models import Appointment, Customer, Resource, Service


@dataclass(frozen=True)
class AppointmentFilter:
    """Search criteria for appointments. Every field is optional (FR-09)."""

    date_from: datetime | None = None
    date_to: datetime | None = None
    customer_id: int | None = None
    resource_id: int | None = None
    status: str | None = None


class CustomerReader(Protocol):
    """Anything that can look up a customer by id."""

    def get(self, record_id: int) -> Customer | None:
        """Return the customer with this id, or None if it does not exist."""


class ServiceReader(Protocol):
    """Anything that can look up a service by id."""

    def get(self, record_id: int) -> Service | None:
        """Return the service with this id, or None if it does not exist."""


class ResourceLocker(Protocol):
    """Anything that can load a resource and lock it for the transaction."""

    def get_for_update(self, resource_id: int) -> Resource | None:
        """Return the resource and keep it locked until commit or rollback."""


class AppointmentStore(Protocol):
    """Persistence operations the appointment service needs."""

    def get(self, record_id: int) -> Appointment | None:
        """Return the appointment with this id, or None if it does not exist."""

    def save(self, record: Appointment) -> Appointment:
        """Insert or update the appointment; raise a domain error if the database refuses it."""

    def find_overlapping(
        self,
        resource_id: int,
        start: datetime,
        end: datetime,
        exclude_id: int | None = None,
    ) -> list[Appointment]:
        """Confirmed appointments of the resource that intersect [start, end)."""

    def search(self, criteria: AppointmentFilter) -> list[Appointment]:
        """Appointments that match every criterion that is set."""

    def commit(self) -> None:
        """Make the changes of the current transaction permanent."""

    def rollback(self) -> None:
        """Undo the changes of the current transaction."""
