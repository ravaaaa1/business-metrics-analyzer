from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from pydantic import ValidationError as SchemaError
from sqlalchemy.orm import sessionmaker
from src.database import Base, make_engine
from src.models import User, Product, MetricSetting
from src.schemas.sale import SaleCreate, SaleUpdate
from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.services.sale_service import SaleService
from src.services.manager_service import ManagerService
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork

DATA = dict(sale_date="2026-01-03", month="2026-01", revenue=100, cost=70,
            orders_count=4, product_id=1, manager_id=1)


@pytest.fixture
def uow():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    u = UnitOfWork(sessionmaker(engine))
    with u:
        u.users.add(User(username="ivan", email="ivan@example.org", role="manager", password_hash="!"))
        u.products.add(Product(name="Книга", category="Учебники", price=25))
        for name in ("cost", "profitability", "revenue", "avg_check"):
            u.session.add(MetricSetting(metric_name=name, formula=name))
    yield u
    engine.dispose()


@pytest.mark.parametrize("changes", [dict(revenue=0), dict(revenue=-1), dict(cost=-1),
                                     dict(orders_count=0), dict(month="2026-02")])
def test_invalid_input(changes):
    with pytest.raises(SchemaError):
        SaleCreate(**(DATA | changes))


def test_sale_lifecycle(uow):
    svc = SaleService(uow)
    sale = svc.create(SaleCreate(**DATA))
    assert svc.list_by_month("2026-01") == [sale]
    assert svc.update(sale.id, SaleUpdate(cost=75)).cost == 75
    with pytest.raises(ConflictError):
        ManagerService(uow).delete(1)
    svc.delete(sale.id)
    with pytest.raises(NotFoundError):
        svc.get(sale.id)


def test_fake_product_missing():
    fake = MagicMock()
    fake.__enter__.return_value = SimpleNamespace(products=SimpleNamespace(get=lambda _: None))
    with pytest.raises(ValidationError, match="Товар"):
        SaleService(fake).create(SaleCreate(**DATA))


def test_rollback(uow):
    with pytest.raises(RuntimeError):
        with uow:
            uow.products.add(Product(name="Лишний", category="А", price=2))
            uow.session.flush()
            raise RuntimeError()
    with uow:
        assert len(uow.products.all()) == 1


def test_kpi(uow):
    svc = KpiService(uow)
    assert svc.calculate_for_month("2026-01")["profitability"] == 0
    sale = SaleService(uow).create(SaleCreate(**DATA))
    assert svc.calculate_for_month("2026-01") == dict(revenue=100, cost=70, profitability=30, avg_check=25)
    SaleService(uow).update(sale.id, SaleUpdate(revenue=200))
    assert svc.calculate_for_month("2026-01")["avg_check"] == Decimal("50.00")
    with uow:
        assert len(uow.kpi.all()) == 4
