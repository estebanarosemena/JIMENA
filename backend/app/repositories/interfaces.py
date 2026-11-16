"""Repository contracts (structural interfaces) used by the service layer.

`AppointmentService` is written against these protocols, not against the SQL
repositories. The SQL repositories satisfy them without inheriting from anything, and
the unit tests satisfy them with small in-memory fakes.
"""

from datetime import datetime
from typing import Protocol

from app.models import Appointment, Customer, Resource, Service


class CustomerReader(Protocol):
    def get(self, record_id: int) -> Customer | None: ...


class ServiceReader(Protocol):
    def get(self, record_id: int) -> Service | None: ...


class ResourceLocker(Protocol):
    def get_for_update(self, resource_id: int) -> Resource | None: ...


class AppointmentStore(Protocol):
    def get(self, record_id: int) -> Appointment | None: ...

    def find_overlapping(
        self, resource_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Appointment]: ...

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
    ) -> list[Appointment]: ...

    def save(self, record: Appointment) -> Appointment: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
