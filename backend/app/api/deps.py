"""Composition root: builds the object graph of every request.

This is the only module that knows which concrete repositories are used
(Dependency Injection, Section 4.3.4). It also provides the security
dependencies: get_current_user (401) and require_roles (403).
"""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.errors import AuthenticationError, PermissionDeniedError
from app.models import ROLE_ADMIN, ROLE_STAFF, User
from app.repositories.appointment import AppointmentRepository
from app.repositories.customer import CustomerRepository
from app.repositories.resource import ResourceRepository
from app.repositories.service import ServiceRepository
from app.repositories.user import UserRepository
from app.services.appointment_service import AppointmentService
from app.services.auth_service import AuthService
from app.services.catalog_service import ResourceService, ServiceCatalogService
from app.services.customer_service import CustomerService

bearer = HTTPBearer(auto_error=False)


def get_appointment_service(db: Session = Depends(get_db)) -> AppointmentService:
    """AppointmentService wired with the SQL repositories of this request."""
    return AppointmentService(
        appointments=AppointmentRepository(db),
        customers=CustomerRepository(db),
        services=ServiceRepository(db),
        resources=ResourceRepository(db),
    )


def get_customer_service(db: Session = Depends(get_db)) -> CustomerService:
    """CustomerService wired with the SQL repositories of this request."""
    return CustomerService(CustomerRepository(db), AppointmentRepository(db))


def get_service_catalog(db: Session = Depends(get_db)) -> ServiceCatalogService:
    """ServiceCatalogService wired with the SQL repositories of this request."""
    return ServiceCatalogService(ServiceRepository(db), AppointmentRepository(db))


def get_resource_service(db: Session = Depends(get_db)) -> ResourceService:
    """ResourceService wired with the SQL repositories of this request."""
    return ResourceService(ResourceRepository(db), AppointmentRepository(db))


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """AuthService wired with the user repository of this request."""
    return AuthService(UserRepository(db))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    auth: AuthService = Depends(get_auth_service),
) -> User:
    """The authenticated user. Requests without a valid token get 401."""
    if credentials is None:
        raise AuthenticationError("Authentication required.")
    return auth.user_from_token(credentials.credentials)


def require_roles(*roles: str) -> Callable[..., User]:
    """Build a dependency that returns 403 when the user's role is not allowed."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise PermissionDeniedError("Your role does not allow this action.")
        return user

    return checker


admin_only = Depends(require_roles(ROLE_ADMIN))
any_role = Depends(require_roles(ROLE_ADMIN, ROLE_STAFF))
