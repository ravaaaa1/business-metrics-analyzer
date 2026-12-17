from contextlib import nullcontext
from types import SimpleNamespace

from src.models import Sale
from src.schemas.sale import SaleCreate
from src.services.sale_service import SaleService
from test_business_logic import DATA


class FakeSaleRepository:
    def __init__(self):
        self.items: dict[int, Sale] = {}

    def add(self, sale: Sale) -> None:
        sale.id = len(self.items) + 1
        self.items[sale.id] = sale


def test_sale_creation_with_fake_repository():
    sales = FakeSaleRepository()
    uow = nullcontext(SimpleNamespace(
        sales=sales,
        products=SimpleNamespace(get=lambda _: object()),
        users=SimpleNamespace(get=lambda _: SimpleNamespace(role="manager")),
        session=SimpleNamespace(flush=lambda: None),
    ))

    result = SaleService(uow).create(SaleCreate(**DATA))

    saved = sales.items[result.id]
    assert saved.status == "won"
    assert result.month == DATA["month"]
    assert result.revenue == DATA["revenue"]
