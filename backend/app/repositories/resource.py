from sqlalchemy import func, select

from app.models import Resource
from app.repositories.base import BaseRepository


class ResourceRepository(BaseRepository[Resource]):
    model = Resource

    def get_by_name(self, name: str) -> Resource | None:
        stmt = select(Resource).where(func.lower(Resource.name) == name.strip().lower())
        return self.session.scalars(stmt).first()

    def get_for_update(self, resource_id: int) -> Resource | None:
        """Load a resource and lock its row until the transaction ends.

        Bookings for the same resource are therefore processed one at a time, so the
        availability check that follows cannot be invalidated by a concurrent request.
        """
        stmt = select(Resource).where(Resource.id == resource_id).with_for_update()
        return self.session.scalars(stmt).first()

    def list_all(self, only_active: bool = False) -> list[Resource]:
        stmt = select(Resource).order_by(Resource.name)
        if only_active:
            stmt = stmt.where(Resource.active.is_(True))
        return list(self.session.scalars(stmt))
