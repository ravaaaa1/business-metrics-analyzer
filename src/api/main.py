from typing import Annotated

from fastapi import FastAPI, Body, Depends
from fastapi.responses import JSONResponse
from src.domain.exceptions import DomainError, NotFoundError, ValidationError, ConflictError
from src.schemas.sale import Month, SaleCreate, SaleImportItem, SaleImportRead, SaleRead, SaleUpdate
from src.schemas.manager import ManagerData, ManagerRead
from src.services.sale_service import SaleService
from src.services.manager_service import ManagerService
from src.infrastructure.external.rate_client import RateClient, fetch_rates_concurrently
from src.uow import UnitOfWork
from src.api.catalog import router as catalog

app = FastAPI(title="Business Metrics Analyzer")
app.include_router(catalog)


@app.exception_handler(DomainError)
async def domain_error(request, exc):
    code = {NotFoundError: 404, ValidationError: 422, ConflictError: 409}.get(type(exc), 502)
    body = {"detail": str(exc)}
    if isinstance(exc, ValidationError):
        body["field"] = exc.field
    return JSONResponse(status_code=code, content=body)


def sales():
    return SaleService(UnitOfWork())


@app.post("/sales", status_code=201)
def create(data: SaleCreate, service=Depends(sales)) -> SaleRead:
    return service.create(data)


@app.post("/sales/import/{month}")
def import_sales(
    month: Month,
    items: Annotated[list[SaleImportItem], Body(min_length=1, max_length=500)],
    service=Depends(sales),
) -> list[SaleImportRead]:
    return service.import_month(month, items)


@app.get("/sales")
def list_sales(month: Month, service=Depends(sales)) -> list[SaleRead]:
    return service.list_by_month(month)


@app.get("/sales/{sale_id}")
def get(sale_id: int, service=Depends(sales)) -> SaleRead:
    return service.get(sale_id)


@app.put("/sales/{sale_id}")
def update(sale_id: int, data: SaleUpdate, service=Depends(sales)) -> SaleRead:
    return service.update(sale_id, data)


@app.delete("/sales/{sale_id}", status_code=204)
def delete(sale_id: int, service=Depends(sales)):
    service.delete(sale_id)


@app.post("/managers", status_code=201)
def create_manager(data: ManagerData) -> ManagerRead:
    return ManagerService(UnitOfWork()).create(data)


@app.get("/managers/{manager_id}")
def get_manager(manager_id: int) -> ManagerRead:
    return ManagerService(UnitOfWork()).get(manager_id)


@app.put("/managers/{manager_id}")
def update_manager(manager_id: int, data: ManagerData) -> ManagerRead:
    return ManagerService(UnitOfWork()).update(manager_id, data)


@app.delete("/managers/{manager_id}", status_code=204)
def delete_manager(manager_id: int):
    ManagerService(UnitOfWork()).delete(manager_id)


@app.get("/rates/{base}/{target}")
def rate(base: str, target: str):
    return RateClient().get_rate(base, target)


@app.post("/rates/batch")
async def rates(pairs: list[tuple[str, str]]):
    return await fetch_rates_concurrently(pairs)

from src.api.celery_routes import router as celery_router
app.include_router(celery_router)

from src.api.background_routes import router as background_router
app.include_router(background_router, prefix='/local')
