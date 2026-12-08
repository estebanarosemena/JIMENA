"""Appointment bodies.

A client never sends end_time: the service computes it from the duration of
the service. start_time must carry an explicit UTC offset (BR-10); a naive
date-time such as "2027-01-07T09:00:00" is rejected with 422.
"""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict


class AppointmentCreate(BaseModel):
    """Data a client sends to book an appointment (FR-05)."""

    model_config = ConfigDict(extra="forbid")

    customer_id: int
    service_id: int
    resource_id: int
    start_time: AwareDatetime


class AppointmentUpdate(BaseModel):
    """Fields that may be changed when an appointment is modified (FR-07)."""

    model_config = ConfigDict(extra="forbid")

    customer_id: int | None = None
    service_id: int | None = None
    resource_id: int | None = None
    start_time: AwareDatetime | None = None


class AppointmentRead(BaseModel):
    """Appointment as returned by the API. Times are in UTC."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    service_id: int
    resource_id: int
    created_by: int
    start_time: datetime
    end_time: datetime
    status: str


class AppointmentSearch(BaseModel):
    """Query parameters of GET /api/appointments (FR-09, FR-11)."""

    model_config = ConfigDict(extra="forbid")

    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None
    customer_id: int | None = None
    resource_id: int | None = None
    status: Literal["confirmed", "cancelled"] | None = None
