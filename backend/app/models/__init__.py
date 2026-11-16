"""ORM models. Importing this package registers every table on `Base.metadata`."""

from app.models.appointment import Appointment
from app.models.base import Base
from app.models.customer import Customer
from app.models.resource import Resource
from app.models.service import Service
from app.models.user import User

__all__ = ["Appointment", "Base", "Customer", "Resource", "Service", "User"]
