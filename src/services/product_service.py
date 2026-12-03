from src.domain.exceptions import NotFoundError
from src.models import Product
from src.schemas.catalog import ProductData, ProductRead
from src.uow import UnitOfWork


class ProductService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def _find(self, product_id: int) -> Product:
        product = self.uow.products.get(product_id)
        if product is None:
            raise NotFoundError(f"Product {product_id} was not found")
        return product

    def list(self) -> list[ProductRead]:
        with self.uow as uow:
            return [ProductRead.model_validate(row) for row in uow.products.list_all()]

    def get(self, product_id: int) -> ProductRead:
        with self.uow:
            return ProductRead.model_validate(self._find(product_id))

    def create(self, data: ProductData) -> ProductRead:
        with self.uow as uow:
            product = Product(**data.model_dump())
            uow.products.add(product)
            uow.flush()
            return ProductRead.model_validate(product)

    def update(self, product_id: int, data: ProductData) -> ProductRead:
        with self.uow:
            product = self._find(product_id)
            for key, value in data.model_dump().items():
                setattr(product, key, value)
            return ProductRead.model_validate(product)

    def delete(self, product_id: int) -> None:
        with self.uow as uow:
            uow.products.delete(self._find(product_id))
