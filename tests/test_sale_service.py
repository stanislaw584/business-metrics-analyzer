from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError as SchemaError
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.models import Sale
from src.schemas.sale import SaleCreate, SaleUpdate
from src.services.manager_service import ManagerService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork


def payload(**changes):
    values = dict(sale_date="2026-03-01", month="2026-03", revenue="20.00", cost="2.00",
                  orders_count=1, manager_id=1, product_id=1)
    return dict(values, **changes)


class FakeSales:
    def __init__(self):
        self.items = {}

    def add(self, sale):
        sale.id = len(self.items) + 1
        self.items[sale.id] = sale


def test_create_without_database():
    sales = FakeSales()
    uow = SimpleNamespace(sales=sales, products={1: object()}, managers={1: object()}, flush=Mock())
    dto = SaleService(nullcontext(uow)).create(SaleCreate(**payload()))
    assert dto.id == 1
    assert dto.month == sales.items[1].month


@pytest.mark.parametrize("changes", [
    {"revenue": 0}, {"revenue": -1}, {"cost": -1}, {"orders_count": 0},
    {"manager_id": 2**31}, {"product_id": 2**31}, {"orders_count": 2**31},
    {"month": "2026-02"}, {"month": "2026-13"},
])
def test_bad_input(changes):
    with pytest.raises(SchemaError):
        SaleCreate(**payload(**changes))


def test_sale_service(sample):
    uow = UnitOfWork(sessionmaker(sample.get_bind()))
    service = SaleService(uow)
    sale = service.create(SaleCreate(**payload()))
    assert service.get(sale.id) == sale
    assert service.list("2026-03") == [sale]
    assert service.update(sale.id, SaleUpdate(revenue=25)).revenue == 25
    with pytest.raises(ValidationError) as error:
        service.create(SaleCreate(**payload(product_id=999)))
    assert error.value.field == "product_id"
    with pytest.raises(ConflictError):
        ManagerService(uow).delete(1)
    service.delete(sale.id)
    with pytest.raises(NotFoundError):
        service.get(sale.id)


def test_unit_of_work_rolls_back_after_flush(sample):
    uow = UnitOfWork(sessionmaker(sample.get_bind()))
    count_sales = select(func.count()).select_from(Sale)
    before = sample.scalar(count_sales)
    with pytest.raises(RuntimeError, match="rollback"):
        with uow:
            uow.sales.add(Sale(**SaleCreate(**payload()).model_dump()))
            uow.flush()
            assert uow.session.scalar(count_sales) == before + 1
            raise RuntimeError("rollback")
    assert sample.scalar(count_sales) == before


def test_zero_revenue_database_constraint(sample):
    sale = Sale(**SaleCreate(**payload()).model_dump())
    sale.revenue = 0
    with pytest.raises(ConflictError):
        with UnitOfWork(sessionmaker(sample.get_bind())) as uow:
            uow.sales.add(sale)
