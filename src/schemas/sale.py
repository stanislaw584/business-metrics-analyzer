from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Month = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
Revenue = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Cost = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
PositiveInt = Annotated[int, Field(gt=0, le=2_147_483_647)]


class SaleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sale_date: date
    month: Month
    revenue: Revenue
    cost: Cost
    orders_count: PositiveInt
    manager_id: PositiveInt
    product_id: PositiveInt

    @model_validator(mode="after")
    def check_month(self):
        if self.month != self.sale_date.isoformat()[:7]:
            raise ValueError("month must match sale_date")
        return self


class SaleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revenue: Revenue | None = None
    cost: Cost | None = None
    orders_count: PositiveInt | None = None

    @model_validator(mode="after")
    def check_changes(self):
        if not self.model_fields_set or any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Supply at least one field. Values must be non-null.")
        return self


class SaleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sale_date: date
    month: str
    revenue: Decimal
    cost: Decimal
    orders_count: int
    manager_id: int
    product_id: int
