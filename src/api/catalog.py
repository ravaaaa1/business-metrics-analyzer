from decimal import Decimal
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from src.models import Kpi, Product
from src.schemas.sale import Month
from src.services.catalog import CatalogService
from src.uow import UnitOfWork

router = APIRouter()


class ProductData(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    price: Decimal = Field(ge=0, decimal_places=2, max_digits=10)
    description: str | None = None


class MetricData(BaseModel):
    period: Month
    metric_name: str = Field(min_length=1, max_length=50)
    value: Decimal = Field(max_digits=18, decimal_places=4)

class ProductRead(ProductData):
    model_config = ConfigDict(from_attributes=True)
    id: int


def products_service():
    return CatalogService(UnitOfWork(), "products", Product, ProductRead)


@router.post("/products", status_code=201)
def create_products(data: ProductData) -> ProductRead:
    return products_service().save(data)


@router.get("/products/{item_id}")
def get_products(item_id: int) -> ProductRead:
    return products_service().get(item_id)


@router.put("/products/{item_id}")
def update_products(item_id: int, data: ProductData) -> ProductRead:
    return products_service().save(data, item_id)


@router.delete("/products/{item_id}", status_code=204)
def delete_products(item_id: int):
    products_service().delete(item_id)


class MetricRead(MetricData):
    model_config = ConfigDict(from_attributes=True)
    id: int


def kpi_service():
    return CatalogService(UnitOfWork(), "kpi", Kpi, MetricRead)


@router.post("/kpi", status_code=201)
def create_kpi(data: MetricData) -> MetricRead:
    return kpi_service().save(data)


@router.get("/kpi/{item_id}")
def get_kpi(item_id: int) -> MetricRead:
    return kpi_service().get(item_id)


@router.put("/kpi/{item_id}")
def update_kpi(item_id: int, data: MetricData) -> MetricRead:
    return kpi_service().save(data, item_id)


@router.delete("/kpi/{item_id}", status_code=204)
def delete_kpi(item_id: int):
    kpi_service().delete(item_id)
