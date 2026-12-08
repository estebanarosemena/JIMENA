"""services table: what can be booked and how long it lasts (FR-04)."""

from sqlalchemy import Boolean, CheckConstraint, Identity, Integer, String, Text, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Service(Base):
    """A service offered by the business."""

    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint(
            "duration_minutes BETWEEN 5 AND 480", name="ck_services_duration"
        ),
    )

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, server_default=true(), default=True)
