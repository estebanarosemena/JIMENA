"""Queries on the customers table."""

from sqlalchemy import func, or_, select

from app.models import Customer
from app.repositories.base import BaseRepository


class CustomerRepository(BaseRepository[Customer]):
    """Reads and writes customers."""

    model = Customer

    def search(self, text: str | None = None, limit: int = 100) -> list[Customer]:
        """Customers whose name, email or phone contains `text` (FR-03)."""
        stmt = select(Customer).order_by(func.lower(Customer.name)).limit(limit)
        if text:
            pattern = f"%{text.lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(Customer.name).like(pattern),
                    func.lower(Customer.email).like(pattern),
                    Customer.phone.like(pattern),
                )
            )
        return list(self.session.scalars(stmt))
