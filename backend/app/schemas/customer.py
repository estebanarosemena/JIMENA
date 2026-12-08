"""Customer bodies. A customer needs a name and at least an email or a phone."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

PHONE_PATTERN = r"^\+?[0-9 ]{6,20}$"


class CustomerCreate(BaseModel):
    """Data a client sends to register a customer (FR-02)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)

    @model_validator(mode="after")
    def require_contact(self) -> "CustomerCreate":
        """At least one way of contacting the customer is mandatory."""
        if self.email is None and self.phone is None:
            raise ValueError("Provide an email or a phone number.")
        return self


class CustomerUpdate(BaseModel):
    """Fields that may be changed. Omitted fields keep their value."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)


class CustomerRead(BaseModel):
    """Customer as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str | None
    phone: str | None
    created_at: datetime
