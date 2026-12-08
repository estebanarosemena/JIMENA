"""Service and resource endpoints (FR-04). Reading is open to every role;
changing the catalogue is reserved to administrators."""

from fastapi import APIRouter, Depends

from app.api.deps import admin_only, any_role, get_resource_service, get_service_catalog
from app.schemas.catalog import (
    DeletionResult,
    ResourceCreate,
    ResourceRead,
    ResourceUpdate,
    ServiceCreate,
    ServiceRead,
    ServiceUpdate,
)
from app.services.catalog_service import ResourceService, ServiceCatalogService

services_router = APIRouter(prefix="/api/services", tags=["services"])
resources_router = APIRouter(prefix="/api/resources", tags=["resources"])


@services_router.get("", response_model=list[ServiceRead], dependencies=[any_role])
def list_services(
    include_inactive: bool = False, svc: ServiceCatalogService = Depends(get_service_catalog)
):
    """Services that can be booked (and inactive ones on request)."""
    return svc.list(include_inactive)


@services_router.post("", response_model=ServiceRead, status_code=201, dependencies=[admin_only])
def create_service(
    payload: ServiceCreate, svc: ServiceCatalogService = Depends(get_service_catalog)
):
    """Add a service."""
    return svc.create(payload)


@services_router.patch("/{service_id}", response_model=ServiceRead, dependencies=[admin_only])
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    svc: ServiceCatalogService = Depends(get_service_catalog),
):
    """Change a service."""
    return svc.update(service_id, payload)


@services_router.delete("/{service_id}", response_model=DeletionResult, dependencies=[admin_only])
def delete_service(service_id: int, svc: ServiceCatalogService = Depends(get_service_catalog)):
    """Delete a service, or deactivate it if it has appointments."""
    return DeletionResult(outcome=svc.delete(service_id))


@resources_router.get("", response_model=list[ResourceRead], dependencies=[any_role])
def list_resources(
    include_inactive: bool = False, svc: ResourceService = Depends(get_resource_service)
):
    """Resources that can be booked (and inactive ones on request)."""
    return svc.list(include_inactive)


@resources_router.post("", response_model=ResourceRead, status_code=201, dependencies=[admin_only])
def create_resource(payload: ResourceCreate, svc: ResourceService = Depends(get_resource_service)):
    """Add a resource."""
    return svc.create(payload)


@resources_router.patch("/{resource_id}", response_model=ResourceRead, dependencies=[admin_only])
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    svc: ResourceService = Depends(get_resource_service),
):
    """Rename or (de)activate a resource."""
    return svc.update(resource_id, payload)


@resources_router.delete("/{resource_id}", response_model=DeletionResult, dependencies=[admin_only])
def delete_resource(resource_id: int, svc: ResourceService = Depends(get_resource_service)):
    """Delete a resource, or deactivate it if it has appointments."""
    return DeletionResult(outcome=svc.delete(resource_id))
