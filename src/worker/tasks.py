from sqlalchemy.exc import OperationalError

from src.services.kpi_service import KpiService
from src.uow import UnitOfWork
from src.worker.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def recalculate_kpi(self, month: str) -> dict[str, str]:
    try:
        metrics = KpiService(UnitOfWork()).calculate_for_month(month)
    except OperationalError as exc:
        raise self.retry(exc=exc)
    return {name: str(value) for name, value in metrics.items()}
