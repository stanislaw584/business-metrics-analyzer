from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.models import Kpi
from src.schemas.kpi import KpiRead

FORMULAS = {
    "revenue": "SUM(revenue)",
    "cost": "SUM(cost)",
    "avg_check": "SUM(revenue) / SUM(orders_count)",
    "profitability": "(SUM(revenue) - SUM(cost)) / SUM(revenue) * 100",
}
CENT = Decimal("0.01")


class KpiService:
    def __init__(self, uow):
        self.uow = uow

    def calculate_for_month(self, month):
        with self.uow as uow:
            revenue, cost, orders = uow.sales.totals(month)
            values = {
                "revenue": revenue.quantize(CENT),
                "cost": cost.quantize(CENT),
                "avg_check": (revenue / orders).quantize(CENT) if orders else Decimal("0.00"),
                "profitability": ((revenue - cost) * 100 / revenue).quantize(CENT) if revenue else Decimal("0.00"),
            }
            for name, value in values.items():
                uow.kpi.ensure_definition(name, FORMULAS[name])
                uow.kpi.upsert(month, name, value)
            return values

    def create(self, data):
        with self.uow as uow:
            if data.metric_name in FORMULAS:
                uow.kpi.ensure_definition(data.metric_name, FORMULAS[data.metric_name])
            elif not uow.kpi.has_definition(data.metric_name):
                raise ValidationError("Неизвестный показатель", "metric_name")
            metric = Kpi(**data.model_dump())
            try:
                uow.kpi.add(metric)
                uow.flush()
            except IntegrityError as exc:
                raise ConflictError("Показатель за этот период уже существует") from exc
            return KpiRead.model_validate(metric)

    def _find(self, uow, metric_id):
        metric = uow.kpi.get(metric_id)
        if metric is None:
            raise NotFoundError("Показатель не найден")
        return metric

    def get(self, metric_id):
        with self.uow as uow:
            return KpiRead.model_validate(self._find(uow, metric_id))

    def list_by_month(self, month):
        with self.uow as uow:
            return [KpiRead.model_validate(row) for row in uow.kpi.list_by_month(month)]

    def update(self, metric_id, data):
        with self.uow as uow:
            metric = self._find(uow, metric_id)
            metric.value = data.value
            return KpiRead.model_validate(metric)

    def delete(self, metric_id):
        with self.uow as uow:
            uow.kpi.delete(self._find(uow, metric_id))
