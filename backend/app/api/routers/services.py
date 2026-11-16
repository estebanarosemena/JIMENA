from fastapi import APIRouter, Depends, Query

from app.api.deps import get_catalog_service, get_current_user, require_roles
from app.schemas.service import DeleteOutcome, ServiceCreate, ServiceRead, ServiceUpdate
from app.services.catalog_service import ServiceCatalogService

router = APIRouter(prefix="/services", tags=["services"], dependencies=[Depends(get_current_user)])
admin_only = Depends(require_roles("admin"))


@router.get("", response_model=list[ServiceRead])
def list_services(
    only_active: bool = Query(default=False),
    service: ServiceCatalogService = Depends(get_catalog_service),
):
    return service.list(only_active)


@router.post("", response_model=ServiceRead, status_code=201, dependencies=[admin_only])
def create_service(payload: ServiceCreate, service: ServiceCatalogService = Depends(get_catalog_service)):
    return service.create(payload)


@router.get("/{service_id}", response_model=ServiceRead)
def get_service(service_id: int, service: ServiceCatalogService = Depends(get_catalog_service)):
    return service.get(service_id)


@router.put("/{service_id}", response_model=ServiceRead, dependencies=[admin_only])
def update_service(
    service_id: int, payload: ServiceUpdate, service: ServiceCatalogService = Depends(get_catalog_service)
):
    return service.update(service_id, payload)


@router.delete("/{service_id}", response_model=DeleteOutcome, dependencies=[admin_only])
def delete_service(service_id: int, service: ServiceCatalogService = Depends(get_catalog_service)):
    return DeleteOutcome(outcome=service.delete(service_id))
