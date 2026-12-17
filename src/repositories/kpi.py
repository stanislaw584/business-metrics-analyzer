from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from src.models import Kpi, MetricSetting
from src.repositories.base import Repository


class KpiRepository(Repository[Kpi]):
    model = Kpi

    def __init__(self, session: Session):
        super().__init__(session)
        self.insert = sqlite_insert if session.get_bind().dialect.name == "sqlite" else pg_insert

    def ensure_definition(self, name, formula):
        statement = self.insert(MetricSetting).values(metric_name=name, formula=formula)
        self.session.execute(statement.on_conflict_do_nothing(index_elements=["metric_name"]))

    def has_definition(self, name):
        return self.session.scalar(select(MetricSetting.id).where(MetricSetting.metric_name == name)) is not None

    def upsert(self, month, name, value):
        statement = self.insert(Kpi).values(period=month, metric_name=name, value=value)
        self.session.execute(statement.on_conflict_do_update(
            index_elements=["period", "metric_name"],
            set_={"value": statement.excluded.value, "calculated_at": func.now()},
        ))

    def list_by_month(self, month):
        return self.session.scalars(select(Kpi).where(Kpi.period == month).order_by(Kpi.metric_name)).all()
