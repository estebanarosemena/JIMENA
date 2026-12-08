"""Bodies for services and resources (the catalogue)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ServiceCreate(BaseModel):
    """Data an administrator sends to create a service (FR-04)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    duration_minutes: int = Field(ge=5, le=480)


class ServiceUpdate(BaseModel):
    """Fields of a service that may be changed."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    duration_minutes: int | None = Field(default=None, ge=5, le=480)
    active: bool | None = None


class ServiceRead(BaseModel):
    """Service as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    duration_minutes: int
    active: bool


class ResourceCreate(BaseModel):
    """Data an administrator sends to create a resource."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)


class ResourceUpdate(BaseModel):
    """Fields of a resource that may be changed."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=100)
    active: bool | None = None


class ResourceRead(BaseModel):
    """Resource as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    active: bool


class DeletionResult(BaseModel):
    """Outcome of a delete request: a record in use is deactivated instead (BR-09)."""

    outcome: Literal["deleted", "deactivated"]
