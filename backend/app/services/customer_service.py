"""Business rules of customers (FR-02, FR-03, BR-09)."""

from app.errors import NotFoundError, ReferenceInUseError
from app.models import Customer
from app.repositories.appointment import AppointmentRepository
from app.repositories.customer import CustomerRepository
from app.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerService:
    """Registers, updates, searches and deletes customers."""

    def __init__(
        self, customers: CustomerRepository, appointments: AppointmentRepository
    ) -> None:
        self.customers = customers
        self.appointments = appointments

    def get(self, customer_id: int) -> Customer:
        """Return one customer or raise NotFoundError."""
        customer = self.customers.get(customer_id)
        if customer is None:
            raise NotFoundError(f"Customer {customer_id} does not exist.")
        return customer

    def search(self, text: str | None = None) -> list[Customer]:
        """Customers matching a free-text search."""
        return self.customers.search(text)

    def create(self, data: CustomerCreate) -> Customer:
        """Register a customer. A duplicate email is reported as DuplicateError."""
        customer = Customer(name=data.name, email=data.email, phone=data.phone)
        self.customers.save(customer)
        self.customers.commit()
        return customer

    def update(self, customer_id: int, data: CustomerUpdate) -> Customer:
        """Change the fields that were sent; the contact rule is checked by the database."""
        customer = self.get(customer_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(customer, field, value)
        self.customers.save(customer)
        self.customers.commit()
        return customer

    def delete(self, customer_id: int) -> None:
        """Delete a customer without appointments (BR-09)."""
        customer = self.get(customer_id)
        if self.appointments.exists_for("customer_id", customer_id):
            raise ReferenceInUseError(
                "The customer has appointments and cannot be deleted."
            )
        self.customers.delete(customer)
        self.customers.commit()
