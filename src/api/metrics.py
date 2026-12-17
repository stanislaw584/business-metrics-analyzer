
from fastapi import APIRouter, BackgroundTasks, Depends, Response

from src.api.dependencies import get_uow
from src.schemas.kpi import KpiCreate, KpiRead, KpiUpdate, Month
from src.schemas.sale import PositiveInt
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork

router = APIRouter(tags=["KPI"])


def _recalculate(month: str, session_factory) -> None:
    uow = UnitOfWork(session_factory=session_factory)
    KpiService(uow).calculate_for_month(month)


@router.post("/kpi/recalculate/{month}", status_code=202)
def recalculate(
    month: Month,
    background: BackgroundTasks,
    uow: UnitOfWork = Depends(get_uow)
):
    background.add_task(
        _recalculate,
        month,
        uow.session_factory
    )

    return {"status": "accepted"}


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
def update_metric(
    metric_id: PositiveInt,
    data: KpiUpdate,
    uow=Depends(get_uow)
):
    return KpiService(uow).update(metric_id, data)


@router.delete("/kpi/{metric_id}", status_code=204)
def delete_metric(metric_id: PositiveInt, uow=Depends(get_uow)):
    KpiService(uow).delete(metric_id)
    return Response(status_code=204)
