from sqlalchemy import func, or_, select

from app.models import Customer
from app.repositories.base import BaseRepository


class CustomerRepository(BaseRepository[Customer]):
    model = Customer

    def get_by_email(self, email: str) -> Customer | None:
        stmt = select(Customer).where(func.lower(Customer.email) == email.lower())
        return self.session.scalars(stmt).first()

    def search(self, text: str | None, limit: int, offset: int) -> list[Customer]:
        stmt = select(Customer).order_by(Customer.name, Customer.id)
        if text:
            pattern = f"%{text.strip()}%"
            stmt = stmt.where(or_(Customer.name.ilike(pattern), Customer.email.ilike(pattern)))
        return list(self.session.scalars(stmt.limit(limit).offset(offset)))
