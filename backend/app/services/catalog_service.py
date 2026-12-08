"""Business rules of the catalogue: services and resources (FR-04, BR-09).

A service or resource that already has appointments is deactivated instead of
deleted, so the history of past bookings stays intact.
"""

from app.errors import NotFoundError
from app.models import Resource, Service
from app.repositories.appointment import AppointmentRepository
from app.repositories.resource import ResourceRepository
from app.repositories.service import ServiceRepository
from app.schemas.catalog import ResourceCreate, ResourceUpdate, ServiceCreate, ServiceUpdate


class ServiceCatalogService:
    """Manages the services that can be booked."""

    def __init__(
        self, services: ServiceRepository, appointments: AppointmentRepository
    ) -> None:
        self.services = services
        self.appointments = appointments

    def list(self, include_inactive: bool = False) -> list[Service]:
        """Services, active ones only unless asked otherwise."""
        return self.services.list_all(include_inactive)

    def get(self, service_id: int) -> Service:
        """Return one service or raise NotFoundError."""
        service = self.services.get(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} does not exist.")
        return service

    def create(self, data: ServiceCreate) -> Service:
        """Add a service to the catalogue."""
        service = Service(**data.model_dump(), active=True)
        self.services.save(service)
        self.services.commit()
        return service

    def update(self, service_id: int, data: ServiceUpdate) -> Service:
        """Change a service. Existing appointments keep their stored end time."""
        service = self.get(service_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(service, field, value)
        self.services.save(service)
        self.services.commit()
        return service

    def delete(self, service_id: int) -> str:
        """Delete the service, or deactivate it if it has appointments."""
        service = self.get(service_id)
        if self.appointments.exists_for("service_id", service_id):
            service.active = False
            self.services.save(service)
            self.services.commit()
            return "deactivated"
        self.services.delete(service)
        self.services.commit()
        return "deleted"


class ResourceService:
    """Manages the professionals and rooms whose time is booked."""

    def __init__(
        self, resources: ResourceRepository, appointments: AppointmentRepository
    ) -> None:
        self.resources = resources
        self.appointments = appointments

    def list(self, include_inactive: bool = False) -> list[Resource]:
        """Resources, active ones only unless asked otherwise."""
        return self.resources.list_all(include_inactive)

    def get(self, resource_id: int) -> Resource:
        """Return one resource or raise NotFoundError."""
        resource = self.resources.get(resource_id)
        if resource is None:
            raise NotFoundError(f"Resource {resource_id} does not exist.")
        return resource

    def create(self, data: ResourceCreate) -> Resource:
        """Add a resource."""
        resource = Resource(name=data.name, active=True)
        self.resources.save(resource)
        self.resources.commit()
        return resource

    def update(self, resource_id: int, data: ResourceUpdate) -> Resource:
        """Rename or (de)activate a resource."""
        resource = self.get(resource_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(resource, field, value)
        self.resources.save(resource)
        self.resources.commit()
        return resource

    def delete(self, resource_id: int) -> str:
        """Delete the resource, or deactivate it if it has appointments."""
        resource = self.get(resource_id)
        if self.appointments.exists_for("resource_id", resource_id):
            resource.active = False
            self.resources.save(resource)
            self.resources.commit()
            return "deactivated"
        self.resources.delete(resource)
        self.resources.commit()
        return "deleted"
