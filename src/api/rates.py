from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Body, Depends
from pydantic import StringConstraints

from starlette.concurrency import run_in_threadpool

from src.api.dependencies import get_uow
from src.repositories.exchange_rate import save_rates
from src.infrastructure.external.rate_client import fetch_rates, get_rate

router = APIRouter(prefix="/rates", tags=["rates"])
Currency = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]


@router.get("/{base}/{target}")
def rate(base: Currency, target: Currency):
    return {"base": base, "target": target, "rate": get_rate(base, target)}


@router.post("/import")
async def import_rates(
    pairs: Annotated[list[tuple[Currency, Currency]], Body(min_length=1, max_length=50)],
    uow=Depends(get_uow),
):
    rates = await fetch_rates(pairs)
    period = datetime.now(timezone.utc).strftime("%Y-%m")
    await run_in_threadpool(save_rates, uow, period, rates)
    return rates
