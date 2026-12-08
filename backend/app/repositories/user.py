"""Queries on the users table."""

from sqlalchemy import func, select

from app.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Reads and writes user accounts."""

    model = User

    def get_by_username(self, username: str) -> User | None:
        """Find an account by username, ignoring case."""
        stmt = select(User).where(func.lower(User.username) == username.lower())
        return self.session.scalars(stmt).first()

    def count(self) -> int:
        """Number of accounts."""
        return int(self.session.scalar(select(func.count()).select_from(User)) or 0)
