"""Management of the bookable catalogue: services and resources (FR-04).

Deleting a record that appointments refer to would break history (BR-09), so in that
case the record is deactivated instead: it disappears from new bookings but old
appointments keep pointing at it.
"""

from app.errors import DuplicateError, NotFoundError
from app.models import Resource, Service
from app.repositories import AppointmentRepository, ResourceRepository, ServiceRepository
from app.schemas.resource import ResourceCreate, ResourceUpdate
from app.schemas.service import ServiceCreate, ServiceUpdate

DELETED = "deleted"
DEACTIVATED = "deactivated"


class ServiceCatalogService:
    def __init__(self, services: ServiceRepository, appointments: AppointmentRepository) -> None:
        self.services = services
        self.appointments = appointments

    def create(self, data: ServiceCreate) -> Service:
        self._ensure_name_free(data.name)
        service = Service(
            name=data.name,
            description=data.description,
            duration_minutes=data.duration_minutes,
            active=data.active,
        )
        self.services.save(service)
        self.services.commit()
        return service

    def get(self, service_id: int) -> Service:
        service = self.services.get(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} does not exist.")
        return service

    def list(self, only_active: bool = False) -> list[Service]:
        return self.services.list_all(only_active)

    def update(self, service_id: int, data: ServiceUpdate) -> Service:
        service = self.get(service_id)
        self._ensure_name_free(data.name, ignore_id=service_id)
        service.name = data.name
        service.description = data.description
        service.duration_minutes = data.duration_minutes
        service.active = data.active
        self.services.save(service)
        self.services.commit()
        return service

    def delete(self, service_id: int) -> str:
        service = self.get(service_id)
        if self.appointments.exists_for(service_id=service_id):
            service.active = False
            self.services.save(service)
            self.services.commit()
            return DEACTIVATED
        self.services.delete(service)
        self.services.commit()
        return DELETED

    def _ensure_name_free(self, name: str, ignore_id: int | None = None) -> None:
        existing = self.services.get_by_name(name)
        if existing is not None and existing.id != ignore_id:
            raise DuplicateError("A service with this name already exists.")


class ResourceService:
    def __init__(self, resources: ResourceRepository, appointments: AppointmentRepository) -> None:
        self.resources = resources
        self.appointments = appointments

    def create(self, data: ResourceCreate) -> Resource:
        self._ensure_name_free(data.name)
        resource = Resource(name=data.name, active=data.active)
        self.resources.save(resource)
        self.resources.commit()
        return resource

    def get(self, resource_id: int) -> Resource:
        resource = self.resources.get(resource_id)
        if resource is None:
            raise NotFoundError(f"Resource {resource_id} does not exist.")
        return resource

    def list(self, only_active: bool = False) -> list[Resource]:
        return self.resources.list_all(only_active)

    def update(self, resource_id: int, data: ResourceUpdate) -> Resource:
        resource = self.get(resource_id)
        self._ensure_name_free(data.name, ignore_id=resource_id)
        resource.name = data.name
        resource.active = data.active
        self.resources.save(resource)
        self.resources.commit()
        return resource

    def delete(self, resource_id: int) -> str:
        resource = self.get(resource_id)
        if self.appointments.exists_for(resource_id=resource_id):
            resource.active = False
            self.resources.save(resource)
            self.resources.commit()
            return DEACTIVATED
        self.resources.delete(resource)
        self.resources.commit()
        return DELETED

    def _ensure_name_free(self, name: str, ignore_id: int | None = None) -> None:
        existing = self.resources.get_by_name(name)
        if existing is not None and existing.id != ignore_id:
            raise DuplicateError("A resource with this name already exists.")
