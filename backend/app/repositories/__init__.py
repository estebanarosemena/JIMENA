"""Repository layer: all database access lives here (see NFR-MAI-01)."""

from app.repositories.appointment import AppointmentRepository
from app.repositories.customer import CustomerRepository
from app.repositories.resource import ResourceRepository
from app.repositories.service import ServiceRepository
from app.repositories.user import UserRepository

__all__ = [
    "AppointmentRepository",
    "CustomerRepository",
    "ResourceRepository",
    "ServiceRepository",
    "UserRepository",
]
