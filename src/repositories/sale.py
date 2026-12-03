from decimal import Decimal

from sqlalchemy import func, select

from src.models import Sale
from src.repositories.base import Repository


class SaleRepository(Repository[Sale]):
    model = Sale

    def list_by_month(self, month: str) -> list[Sale]:
        stmt = select(Sale).where(Sale.month == month).order_by(Sale.sale_date, Sale.id)
        return list(self.session.scalars(stmt))

    def totals(self, month: str) -> tuple[Decimal, Decimal, int]:
        stmt = select(func.sum(Sale.revenue), func.sum(Sale.cost), func.sum(Sale.orders_count))
        revenue, cost, orders = self.session.execute(stmt.where(Sale.month == month)).one()
        return revenue or Decimal(0), cost or Decimal(0), orders or 0

    def has_orders(self, manager_id: int) -> bool:
        stmt = select(Sale.id).where(Sale.manager_id == manager_id).limit(1)
        return self.session.scalar(stmt) is not None
