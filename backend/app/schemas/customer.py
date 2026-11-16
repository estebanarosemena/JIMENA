import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class CustomerBase(BaseModel):
    """Mandatory data: a name and at least one way to contact the customer.
    Nothing else is collected, to avoid storing unnecessary personal data."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value

    @field_validator("phone")
    @classmethod
    def normalise_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = re.sub(r"[ \-()]", "", value)
        if not re.fullmatch(r"\+?[0-9]{6,15}", cleaned):
            raise ValueError("Phone must contain 6 to 15 digits, optionally starting with '+'.")
        return cleaned

    @model_validator(mode="after")
    def require_contact(self) -> "CustomerBase":
        if not self.email and not self.phone:
            raise ValueError("Provide at least an email address or a phone number.")
        return self


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(CustomerBase):
    pass


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str | None
    phone: str | None
    created_at: datetime
