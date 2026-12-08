"""Appointment endpoints (FR-05 to FR-09, FR-11). No business rule lives here."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import any_role, get_appointment_service, get_current_user
from app.models import User
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentRead,
    AppointmentSearch,
    AppointmentUpdate,
)
from app.services.appointment_service import AppointmentService

router = APIRouter(prefix="/api/appointments", tags=["appointments"], dependencies=[any_role])


@router.get("", response_model=list[AppointmentRead])
def search_appointments(
    criteria: Annotated[AppointmentSearch, Query()],
    service: AppointmentService = Depends(get_appointment_service),
):
    """Appointments filtered by date range, customer, resource and status."""
    return service.search(criteria)


@router.post("", response_model=AppointmentRead, status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    user: User = Depends(get_current_user),
    service: AppointmentService = Depends(get_appointment_service),
):
    """Book an appointment (409 if the slot is taken)."""
    return service.create(payload, created_by=user.id)


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(
    appointment_id: int, service: AppointmentService = Depends(get_appointment_service)
):
    """One appointment."""
    return service.get(appointment_id)


@router.patch("/{appointment_id}", response_model=AppointmentRead)
def modify_appointment(
    appointment_id: int,
    payload: AppointmentUpdate,
    service: AppointmentService = Depends(get_appointment_service),
):
    """Change customer, service, resource or start time (BR-05)."""
    return service.modify(appointment_id, payload)


@router.post("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel_appointment(
    appointment_id: int, service: AppointmentService = Depends(get_appointment_service)
):
    """Cancel an appointment; its slot becomes free (BR-06)."""
    return service.cancel(appointment_id)
