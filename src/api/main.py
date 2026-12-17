from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse

from src.api.demo import router as demo_router
from src.api.dependencies import get_uow
from src.api.metrics import router
from src.api.rates import router as rates_router
from src.domain.exceptions import ConflictError, ExternalServiceError, NotFoundError, ValidationError
from src.schemas.catalog import ManagerCreate, ManagerDetails, ManagerRead, ProductData, ProductRead
from src.schemas.sale import Month, PositiveInt, SaleCreate, SaleRead, SaleUpdate
from src.services.manager_service import ManagerService
from src.services.product_service import ProductService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork

app = FastAPI(title="Business Metrics Analyzer")
app.include_router(demo_router)
app.include_router(router)
app.include_router(rates_router)
Uow = Annotated[UnitOfWork, Depends(get_uow)]


@app.exception_handler(ValidationError)
async def validation_error(request: Request, exc: ValidationError):
    return JSONResponse({"detail": str(exc), "field": exc.field}, status_code=422)


@app.exception_handler(NotFoundError)
async def not_found(request: Request, exc: NotFoundError):
    return JSONResponse({"detail": str(exc)}, status_code=404)


@app.exception_handler(ConflictError)
async def conflict(request: Request, exc: ConflictError):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.exception_handler(ExternalServiceError)
async def external_error(request: Request, exc: ExternalServiceError):
    return JSONResponse({"detail": str(exc)}, status_code=502)


@app.post("/sales", status_code=201)
def create_sale(data: SaleCreate, uow: Uow) -> SaleRead:
    return SaleService(uow).create(data)


@app.get("/sales")
def list_sales(uow: Uow, month: Month | None = None) -> list[SaleRead]:
    return SaleService(uow).list(month)


@app.get("/sales/{sale_id}")
def get_sale(sale_id: PositiveInt, uow: Uow) -> SaleRead:
    return SaleService(uow).get(sale_id)


@app.put("/sales/{sale_id}")
def update_sale(sale_id: PositiveInt, data: SaleUpdate, uow: Uow) -> SaleRead:
    return SaleService(uow).update(sale_id, data)


@app.delete("/sales/{sale_id}", status_code=204)
def delete_sale(sale_id: PositiveInt, uow: Uow) -> Response:
    SaleService(uow).delete(sale_id)
    return Response(status_code=204)


@app.post("/products", status_code=201)
def create_product(data: ProductData, uow: Uow) -> ProductRead:
    return ProductService(uow).create(data)


@app.get("/products")
def list_products(uow: Uow) -> list[ProductRead]:
    return ProductService(uow).list()


@app.get("/products/{product_id}")
def get_product(product_id: PositiveInt, uow: Uow) -> ProductRead:
    return ProductService(uow).get(product_id)


@app.put("/products/{product_id}")
def update_product(product_id: PositiveInt, data: ProductData, uow: Uow) -> ProductRead:
    return ProductService(uow).update(product_id, data)


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: PositiveInt, uow: Uow) -> Response:
    ProductService(uow).delete(product_id)
    return Response(status_code=204)


@app.post("/managers", status_code=201)
def create_manager(data: ManagerCreate, uow: Uow) -> ManagerRead:
    return ManagerService(uow).create(data)


@app.get("/managers")
def list_managers(uow: Uow) -> list[ManagerRead]:
    return ManagerService(uow).list()


@app.get("/managers/{manager_id}")
def get_manager(manager_id: PositiveInt, uow: Uow) -> ManagerRead:
    return ManagerService(uow).get(manager_id)


@app.put("/managers/{manager_id}")
def update_manager(manager_id: PositiveInt, data: ManagerDetails, uow: Uow) -> ManagerRead:
    return ManagerService(uow).update(manager_id, data)


@app.delete("/managers/{manager_id}", status_code=204)
def delete_manager(manager_id: PositiveInt, uow: Uow) -> Response:
    ManagerService(uow).delete(manager_id)
    return Response(status_code=204)
