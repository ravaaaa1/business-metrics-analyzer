from calendar import monthrange
from datetime import date
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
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

    def has_orders(self, manager_id: int) -> bool:
        stmt = select(Sale.id).where(Sale.manager_id == manager_id, Sale.orders_count > 0).limit(1)
        return self.session.scalar(stmt) is not None

    def import_once(self, deal_id: str, values: dict) -> Sale:
        dialect = self.session.get_bind().dialect.name
        insert = {"sqlite": sqlite_insert, "postgresql": pg_insert}[dialect]
        stmt = (
            insert(Sale).values(deal_id=deal_id, status="won", **values)
            .on_conflict_do_nothing(index_elements=[Sale.deal_id])
            .returning(Sale)
        )
        sale = self.session.scalar(stmt)
        if sale is not None:
            return sale
        existing = select(Sale).where(Sale.deal_id == deal_id)
        return self.session.execute(existing).scalar_one()

