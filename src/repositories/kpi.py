from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import func
from src.models import Kpi
from src.repositories.base import SqlRepository


class SqlKpiRepository(SqlRepository[Kpi]):
    model = Kpi

    def upsert(self, period, metric_name, value):
        insert = {"sqlite": sqlite_insert, "postgresql": pg_insert}[self.session.get_bind().dialect.name]
        stmt = insert(Kpi).values(period=period, metric_name=metric_name, value=value)
        self.session.execute(stmt.on_conflict_do_update(
            index_elements=["period", "metric_name"],
            set_={"value": value, "calculated_at": func.now()},
        ))
