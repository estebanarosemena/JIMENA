from sqlalchemy import func, select

from app.models import Service
from app.repositories.base import BaseRepository


class ServiceRepository(BaseRepository[Service]):
    model = Service

    def get_by_name(self, name: str) -> Service | None:
        stmt = select(Service).where(func.lower(Service.name) == name.strip().lower())
        return self.session.scalars(stmt).first()

    def list_all(self, only_active: bool = False) -> list[Service]:
        stmt = select(Service).order_by(Service.name)
        if only_active:
            stmt = stmt.where(Service.active.is_(True))
        return list(self.session.scalars(stmt))
