from app.errors import DuplicateError, NotFoundError, ReferenceInUseError
from app.models import Customer
from app.repositories import AppointmentRepository, CustomerRepository
from app.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerService:
    def __init__(self, customers: CustomerRepository, appointments: AppointmentRepository) -> None:
        self.customers = customers
        self.appointments = appointments

    def create(self, data: CustomerCreate) -> Customer:
        self._ensure_email_free(data.email)
        customer = Customer(name=data.name, email=data.email, phone=data.phone)
        self.customers.save(customer)
        self.customers.commit()
        return customer

    def get(self, customer_id: int) -> Customer:
        customer = self.customers.get(customer_id)
        if customer is None:
            raise NotFoundError(f"Customer {customer_id} does not exist.")
        return customer

    def search(self, text: str | None, limit: int, offset: int) -> list[Customer]:
        return self.customers.search(text, limit, offset)

    def update(self, customer_id: int, data: CustomerUpdate) -> Customer:
        customer = self.get(customer_id)
        self._ensure_email_free(data.email, ignore_id=customer_id)
        customer.name = data.name
        customer.email = data.email
        customer.phone = data.phone
        self.customers.save(customer)
        self.customers.commit()
        return customer

    def delete(self, customer_id: int) -> None:
        customer = self.get(customer_id)
        # BR-09: history is never deleted implicitly, the deletion is refused instead.
        if self.appointments.exists_for(customer_id=customer_id):
            raise ReferenceInUseError(
                "This customer has appointments and cannot be deleted. "
                "Cancel or keep the history instead."
            )
        self.customers.delete(customer)
        self.customers.commit()

    def _ensure_email_free(self, email: str | None, ignore_id: int | None = None) -> None:
        if not email:
            return
        existing = self.customers.get_by_email(email)
        if existing is not None and existing.id != ignore_id:
            raise DuplicateError("Another customer already uses this email address.")
