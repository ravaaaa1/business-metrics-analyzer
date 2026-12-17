from datetime import date
from decimal import Decimal
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, model_validator

Month = Annotated[str, Field(pattern=r"^(?:[1-9][0-9]{3}|0[1-9][0-9]{2}|00[1-9][0-9]|000[1-9])-(0[1-9]|1[0-2])$")]
Revenue = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Cost = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Positive = Annotated[int, Field(gt=0)]


class SaleCreate(BaseModel):
    sale_date: date
    month: Month
    revenue: Revenue
    cost: Cost
    orders_count: Positive
    manager_id: Positive
    product_id: Positive
    department: str = Field(default="sales", min_length=1, max_length=30)

    @model_validator(mode="after")
    def check_month(self):
        if self.sale_date.isoformat()[:7] != self.month:
            raise ValueError("Месяц должен соответствовать дате продажи")
        return self


class SaleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revenue: Revenue | None = None
    cost: Cost | None = None
    orders_count: Positive | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set or None in self.model_dump(exclude_unset=True).values():
            raise ValueError("Передайте хотя бы одно непустое изменение")
        return self


class SaleRead(SaleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SaleImportItem(SaleCreate):
    model_config = ConfigDict(extra="forbid")
    external_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,42}$")


class SaleImportRead(SaleRead):
    external_id: str

