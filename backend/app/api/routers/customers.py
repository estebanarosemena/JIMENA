"""Customer endpoints (FR-02, FR-03)."""

from fastapi import APIRouter, Depends, Response

from app.api.deps import any_role, get_customer_service
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services.customer_service import CustomerService

router = APIRouter(prefix="/api/customers", tags=["customers"], dependencies=[any_role])


@router.get("", response_model=list[CustomerRead])
def search_customers(q: str | None = None, svc: CustomerService = Depends(get_customer_service)):
    """Customers whose name, email or phone contains `q`."""
    return svc.search(q)


@router.post("", response_model=CustomerRead, status_code=201)
def create_customer(payload: CustomerCreate, svc: CustomerService = Depends(get_customer_service)):
    """Register a customer."""
    return svc.create(payload)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, svc: CustomerService = Depends(get_customer_service)):
    """One customer."""
    return svc.get(customer_id)


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    svc: CustomerService = Depends(get_customer_service),
):
    """Change the fields that are sent."""
    return svc.update(customer_id, payload)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int, svc: CustomerService = Depends(get_customer_service)):
    """Delete a customer without appointments (409 otherwise, BR-09)."""
    svc.delete(customer_id)
    return Response(status_code=204)
