from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_resource_service, require_roles
from app.schemas.resource import ResourceCreate, ResourceRead, ResourceUpdate
from app.schemas.service import DeleteOutcome
from app.services.catalog_service import ResourceService

router = APIRouter(prefix="/resources", tags=["resources"], dependencies=[Depends(get_current_user)])
admin_only = Depends(require_roles("admin"))


@router.get("", response_model=list[ResourceRead])
def list_resources(
    only_active: bool = Query(default=False),
    service: ResourceService = Depends(get_resource_service),
):
    return service.list(only_active)


@router.post("", response_model=ResourceRead, status_code=201, dependencies=[admin_only])
def create_resource(payload: ResourceCreate, service: ResourceService = Depends(get_resource_service)):
    return service.create(payload)


@router.put("/{resource_id}", response_model=ResourceRead, dependencies=[admin_only])
def update_resource(
    resource_id: int, payload: ResourceUpdate, service: ResourceService = Depends(get_resource_service)
):
    return service.update(resource_id, payload)


@router.delete("/{resource_id}", response_model=DeleteOutcome, dependencies=[admin_only])
def delete_resource(resource_id: int, service: ResourceService = Depends(get_resource_service)):
    return DeleteOutcome(outcome=service.delete(resource_id))
