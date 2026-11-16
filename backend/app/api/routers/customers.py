from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_current_user, get_customer_service
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["customers"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[CustomerRead])
def list_customers(
    q: str | None = Query(default=None, description="Search by name or email"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: CustomerService = Depends(get_customer_service),
):
    return service.search(q, limit, offset)


@router.post("", response_model=CustomerRead, status_code=201)
def create_customer(payload: CustomerCreate, service: CustomerService = Depends(get_customer_service)):
    return service.create(payload)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, service: CustomerService = Depends(get_customer_service)):
    return service.get(customer_id)


@router.put("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: int, payload: CustomerUpdate, service: CustomerService = Depends(get_customer_service)
):
    return service.update(customer_id, payload)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int, service: CustomerService = Depends(get_customer_service)):
    service.delete(customer_id)
    return Response(status_code=204)
