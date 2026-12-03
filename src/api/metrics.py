from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from kombu.exceptions import OperationalError as BrokerError
from redis.exceptions import RedisError

from src.api.dependencies import get_uow
from src.schemas.kpi import KpiCreate, KpiRead, KpiUpdate, Month
from src.schemas.sale import PositiveInt
from src.services.kpi_service import KpiService
from src.worker.celery_app import celery_app
from src.worker.tasks import recalculate_kpi

router = APIRouter(tags=["KPI"])


@router.post("/kpi/recalculate/{month}", status_code=202)
def recalculate(month: Month):
    try:
        task = recalculate_kpi.delay(month)
    except (BrokerError, RedisError) as exc:
        raise HTTPException(503, "Очередь задач недоступна") from exc
    return {"task_id": task.id}


@router.get("/tasks/{task_id}")
def task_status(task_id: UUID):
    try:
        task = celery_app.AsyncResult(str(task_id))
        status = task.state
        result = task.result if status == "SUCCESS" else None
    except RedisError as exc:
        raise HTTPException(503, "Хранилище статусов недоступно") from exc
    return {"status": status, "result": result}


@router.post("/kpi", response_model=KpiRead, status_code=201)
def create_metric(data: KpiCreate, uow=Depends(get_uow)):
    return KpiService(uow).create(data)


@router.get("/kpi", response_model=list[KpiRead])
def list_metrics(month: Month, uow=Depends(get_uow)):
    return KpiService(uow).list_by_month(month)


@router.get("/kpi/{metric_id}", response_model=KpiRead)
def get_metric(metric_id: PositiveInt, uow=Depends(get_uow)):
    return KpiService(uow).get(metric_id)


@router.put("/kpi/{metric_id}", response_model=KpiRead)
def update_metric(metric_id: PositiveInt, data: KpiUpdate, uow=Depends(get_uow)):
    return KpiService(uow).update(metric_id, data)


@router.delete("/kpi/{metric_id}", status_code=204)
def delete_metric(metric_id: PositiveInt, uow=Depends(get_uow)):
    KpiService(uow).delete(metric_id)
    return Response(status_code=204)
