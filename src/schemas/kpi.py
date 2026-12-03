from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from src.schemas.sale import Month

KpiValue = Annotated[Decimal, Field(max_digits=30, decimal_places=4)]


class KpiCreate(BaseModel):
    period: Month
    metric_name: str = Field(min_length=1, max_length=50)
    value: KpiValue


class KpiUpdate(BaseModel):
    value: KpiValue


class KpiRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    period: str
    metric_name: str
    value: Decimal
