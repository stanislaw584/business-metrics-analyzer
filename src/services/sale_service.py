from src.domain.exceptions import NotFoundError, ValidationError
from src.models import Sale
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.uow import UnitOfWork


class SaleService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def _find(self, sale_id: int) -> Sale:
        sale = self.uow.sales.get(sale_id)
        if sale is None:
            raise NotFoundError(f"Sale {sale_id} was not found")
        return sale

    def create(self, data: SaleCreate) -> SaleRead:
        with self.uow as uow:
            if uow.products.get(data.product_id) is None:
                raise ValidationError("Unknown product", "product_id")
            if uow.managers.get(data.manager_id) is None:
                raise ValidationError("Unknown manager", "manager_id")
            sale = Sale(**data.model_dump())
            uow.sales.add(sale)
            uow.flush()
            return SaleRead.model_validate(sale)

    def get(self, sale_id: int) -> SaleRead:
        with self.uow:
            return SaleRead.model_validate(self._find(sale_id))

    def list(self, month: str | None = None) -> list[SaleRead]:
        with self.uow as uow:
            sales = uow.sales.list_by_month(month) if month else uow.sales.list_all()
            return [SaleRead.model_validate(sale) for sale in sales]

    def update(self, sale_id: int, data: SaleUpdate) -> SaleRead:
        with self.uow:
            sale = self._find(sale_id)
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(sale, field, value)
            return SaleRead.model_validate(sale)

    def delete(self, sale_id: int) -> None:
        with self.uow as uow:
            uow.sales.delete(self._find(sale_id))
