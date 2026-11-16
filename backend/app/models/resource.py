from sqlalchemy import Boolean, Identity, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Resource(Base):
    """A professional or room whose time is booked. Conflict detection (BR-04) is
    evaluated per resource, so two resources may be busy at the same moment."""

    __tablename__ = "resources"
    __table_args__ = (Index("uq_resources_name_lower", text("lower(name)"), unique=True),)

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
