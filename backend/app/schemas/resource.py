from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResourceBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    active: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(ResourceBase):
    pass


class ResourceRead(ResourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
