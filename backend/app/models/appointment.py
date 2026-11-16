from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

STATUS_CONFIRMED = "confirmed"
STATUS_CANCELLED = "cancelled"


class Appointment(Base):
    """A booking of one resource for one customer and one service.

    Times are stored as `timestamptz` (UTC) and form a half-open interval
    `[start_time, end_time)`: an appointment ending at 10:00 does not conflict with
    one starting at 10:00. The non-overlap rule BR-04 is enforced by an exclusion
    constraint created in the Alembic migration `0001_initial_schema`.
    """

    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_appointments_interval"),
        CheckConstraint("status IN ('confirmed', 'cancelled')", name="ck_appointments_status"),
        Index("ix_appointments_start_time", "start_time"),
        Index("ix_appointments_customer_id", "customer_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT"), nullable=False
    )
    resource_id: Mapped[int] = mapped_column(
        ForeignKey("resources.id", ondelete="RESTRICT"), nullable=False
    )
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=STATUS_CONFIRMED)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
