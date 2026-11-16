from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator


class AppointmentCreate(BaseModel):
    """The client chooses who, what, where and when. The end time is never sent by
    the client: the service layer derives it from the service duration."""

    customer_id: int
    service_id: int
    resource_id: int
    start_time: AwareDatetime  # must carry a UTC offset (BR-10)


class AppointmentUpdate(BaseModel):
    customer_id: int | None = None
    service_id: int | None = None
    resource_id: int | None = None
    start_time: AwareDatetime | None = None

    @model_validator(mode="after")
    def at_least_one_field(self) -> "AppointmentUpdate":
        if all(v is None for v in (self.customer_id, self.service_id, self.resource_id, self.start_time)):
            raise ValueError("Provide at least one field to change.")
        return self


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    service_id: int
    resource_id: int
    created_by: int
    start_time: datetime
    end_time: datetime
    status: str
    created_at: datetime
    updated_at: datetime
