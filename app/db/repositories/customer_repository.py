"""Customer persistence operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Customer


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, customer_id: int) -> Customer | None:
        return self.db.get(Customer, customer_id)

    def get_by_code(self, customer_code: str) -> Customer | None:
        return self.db.scalar(select(Customer).where(Customer.customer_code == customer_code))

    def search(self, query: str | None = None, limit: int = 100) -> list[Customer]:
        stmt = select(Customer)
        if query:
            like = f"%{query}%"
            stmt = stmt.where(
                Customer.name.ilike(like)
                | Customer.email.ilike(like)
                | Customer.company.ilike(like)
                | Customer.customer_code.ilike(like)
            )
        return list(self.db.scalars(stmt.order_by(Customer.name).limit(limit)))

    def count(self) -> int:
        return self.db.scalar(select(func.count(Customer.id))) or 0
