"""resources table: the professional or room whose time is booked."""

from sqlalchemy import Boolean, Identity, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Resource(Base):
    """A professional or a room. Conflicts are checked per resource."""

    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(Boolean, server_default=true(), default=True)
