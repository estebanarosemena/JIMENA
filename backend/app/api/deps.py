"""FastAPI dependencies: this is where the object graph of each request is assembled.

Each `get_*_service` function builds a service and hands it the repositories it needs.
Routers declare the service as a parameter and never construct anything themselves
(dependency injection).
"""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.errors import AuthenticationError, PermissionDeniedError
from app.models import User
from app.repositories import (
    AppointmentRepository,
    CustomerRepository,
    ResourceRepository,
    ServiceRepository,
    UserRepository,
)
from app.services.appointment_service import AppointmentService
from app.services.auth_service import AuthService
from app.services.catalog_service import ResourceService, ServiceCatalogService
from app.services.customer_service import CustomerService

bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


def get_customer_service(db: Session = Depends(get_db)) -> CustomerService:
    return CustomerService(CustomerRepository(db), AppointmentRepository(db))


def get_catalog_service(db: Session = Depends(get_db)) -> ServiceCatalogService:
    return ServiceCatalogService(ServiceRepository(db), AppointmentRepository(db))


def get_resource_service(db: Session = Depends(get_db)) -> ResourceService:
    return ResourceService(ResourceRepository(db), AppointmentRepository(db))


def get_appointment_service(db: Session = Depends(get_db)) -> AppointmentService:
    return AppointmentService(
        appointments=AppointmentRepository(db),
        customers=CustomerRepository(db),
        services=ServiceRepository(db),
        resources=ResourceRepository(db),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth: AuthService = Depends(get_auth_service),
) -> User:
    """Reject the request with 401 unless it carries a valid bearer token (FR-12)."""
    if credentials is None:
        raise AuthenticationError("Authentication is required.")
    return auth.user_from_token(credentials.credentials)


def require_roles(*roles: str) -> Callable[[User], User]:
    """Build a dependency that only lets users with one of `roles` through (403 otherwise)."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise PermissionDeniedError("Your role does not allow this operation.")
        return user

    return checker
