"""Queries on the services table."""

from sqlalchemy import func, select

from app.models import Service
from app.repositories.base import BaseRepository


class ServiceRepository(BaseRepository[Service]):
    """Reads and writes services."""

    model = Service

    def list_all(self, include_inactive: bool = False) -> list[Service]:
        """Services ordered by name; inactive ones only on request."""
        stmt = select(Service).order_by(func.lower(Service.name))
        if not include_inactive:
            stmt = stmt.where(Service.active.is_(True))
        return list(self.session.scalars(stmt))
