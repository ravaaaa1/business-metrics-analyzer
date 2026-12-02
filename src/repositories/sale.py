from calendar import monthrange
from datetime import date
from sqlalchemy import func, select
from src.models import Sale
from src.repositories.base import SqlRepository


class SqlSaleRepository(SqlRepository[Sale]):
    model = Sale

    def period_filter(self, month):
        year, number = map(int, month.split("-"))
        start = date(year, number, 1)
        end = date(year, number, monthrange(year, number)[1])
        return (Sale.status == "won", Sale.sale_date.between(start, end))

    def list_by_month(self, month):
        return list(self.session.scalars(select(Sale).where(*self.period_filter(month)).order_by(Sale.sale_date, Sale.id)))

    def totals(self, month):
        columns = [func.coalesce(func.sum(field), 0) for field in (Sale.revenue, Sale.cost, Sale.orders_count)]
        return self.session.execute(select(*columns).where(*self.period_filter(month))).one()

    def has_manager(self, manager_id):
        return self.session.scalar(select(Sale.id).where(Sale.manager_id == manager_id).limit(1)) is not None

