from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_appointment_service, get_current_user
from app.models import User
from app.schemas.appointment import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.services.appointment_service import AppointmentService

router = APIRouter(
    prefix="/appointments", tags=["appointments"], dependencies=[Depends(get_current_user)]
)


@router.get("", response_model=list[AppointmentRead])
def search_appointments(
    date_from: datetime | None = Query(default=None, description="Start of range, with UTC offset"),
    date_to: datetime | None = Query(default=None, description="End of range (exclusive)"),
    customer_id: int | None = None,
    resource_id: int | None = None,
    status: Literal["confirmed", "cancelled"] | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: AppointmentService = Depends(get_appointment_service),
):
    return service.search(
        date_from=date_from,
        date_to=date_to,
        customer_id=customer_id,
        resource_id=resource_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AppointmentRead, status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    user: User = Depends(get_current_user),
    service: AppointmentService = Depends(get_appointment_service),
):
    return service.create(payload, created_by=user.id)


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(appointment_id: int, service: AppointmentService = Depends(get_appointment_service)):
    return service.get(appointment_id)


@router.put("/{appointment_id}", response_model=AppointmentRead)
def modify_appointment(
    appointment_id: int,
    payload: AppointmentUpdate,
    service: AppointmentService = Depends(get_appointment_service),
):
    return service.modify(appointment_id, payload)


@router.patch("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel_appointment(appointment_id: int, service: AppointmentService = Depends(get_appointment_service)):
    return service.cancel(appointment_id)
