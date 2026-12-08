"""SQLAlchemy classes. Each class describes one table of the schema (Section 4.4)."""

from app.models.appointment import STATUS_CANCELLED, STATUS_CONFIRMED, Appointment
from app.models.base import Base
from app.models.customer import Customer
from app.models.resource import Resource
from app.models.service import Service
from app.models.user import ROLE_ADMIN, ROLE_STAFF, User

__all__ = [
    "Appointment",
    "Base",
    "Customer",
    "Resource",
    "Service",
    "User",
    "ROLE_ADMIN",
    "ROLE_STAFF",
    "STATUS_CANCELLED",
    "STATUS_CONFIRMED",
]
