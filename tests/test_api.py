from datetime import date
from unittest.mock import patch
import httpx
import pytest
from celery.contrib.testing.worker import start_worker
from celery import Celery
from sqlalchemy.exc import OperationalError
from src.api.main import app, sales
from src.services.sale_service import SaleService
from src.services.kpi_service import KpiService
from src.models import Sale, User
from src.worker.tasks import recalculate_kpi
from test_business_logic import DATA, uow


@pytest.mark.asyncio
async def test_http_and_background(uow):
    app.dependency_overrides[sales] = lambda: SaleService(uow)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/sales", json=DATA)
            assert response.status_code == 201
            path = f"/sales/{response.json()['id']}"
            assert (await client.get(path)).status_code == 200
            assert (await client.put(path, json={"cost": 60})).status_code == 200
            assert (await client.post("/sales", json=DATA | {"product_id": 99})).status_code == 422
            with patch("src.api.main.UnitOfWork", return_value=uow):
                assert (await client.delete("/managers/1")).status_code == 409
            with patch("src.api.background_routes.UnitOfWork", return_value=uow):
                assert (await client.post("/local/kpi/recalculate/2026-01")).status_code == 202
            with uow:
                assert len(uow.kpi.all()) == 4
            assert (await client.delete(path)).status_code == 204
            assert (await client.get(path)).status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_local_kpi_rejects_invalid_month_without_recalculation():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        with patch("src.api.background_routes.recalculate_local") as recalculate:
            response = await client.post("/local/kpi/recalculate/2026-13")

    assert response.status_code == 422
    recalculate.assert_not_called()


@pytest.mark.asyncio
async def test_worker_result(uow):
    test_app = Celery("test", broker="memory://", backend="cache+memory://", set_as_current=False)
    task = test_app.task(recalculate_kpi.run, name="test.recalculate")
    with (
        patch("src.worker.tasks.UnitOfWork", return_value=uow),
        patch("src.api.celery_routes.celery_app", test_app),
        patch("src.api.celery_routes.recalculate_kpi", task),
        start_worker(test_app, pool="solo", perform_ping_check=False),
    ):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            accepted = await client.post("/kpi/recalculate/2026-02")
            assert accepted.status_code == 202
            task_id = accepted.json()["task_id"]
            result = test_app.AsyncResult(task_id)
            assert result.get(timeout=8)["profitability"] == "0.00"
            status = await client.get(f"/tasks/{task_id}")
            assert status.json() == {
                "status": "SUCCESS", "result": result.result,
            }


@pytest.mark.asyncio
async def test_manager_lifecycle_and_role_guard(uow):
    profile = {"username": "demo-manager", "email": "demo@example.org"}
    changed = profile | {"email": "updated@example.org"}
    with uow:
        analyst = User(username="analyst", email="analyst@example.org", role="analyst", password_hash="!")
        uow.users.add(analyst)
        uow.session.flush()
        analyst_id = analyst.id
    with patch("src.api.main.UnitOfWork", return_value=uow):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post("/managers", json=profile)
            assert response.status_code == 201
            manager_id = response.json()["id"]
            path = f"/managers/{manager_id}"
            assert response.json() == profile | {"id": manager_id}
            assert (await client.post("/managers", json=profile)).status_code == 409
            assert (await client.get(path)).json() == response.json()
            assert (await client.put(path, json=changed)).json() == changed | {"id": manager_id}
            assert (await client.delete(path)).status_code == 204
            assert (await client.get(path)).status_code == 404
            assert (await client.put(f"/managers/{analyst_id}", json=changed)).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize(("resource", "data", "changes"), [
    ("products", {"name": "Планшет", "category": "Техника", "price": "250.00"}, {"price": "280.00"}),
    ("kpi", {"period": "2026-01", "metric_name": "cost", "value": "70.0000"}, {"value": "60.0000"}),
])
async def test_catalog_lifecycle(uow, resource, data, changes):
    with patch("src.api.catalog.UnitOfWork", return_value=uow):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            created = await client.post(f"/{resource}", json=data)
            assert created.status_code == 201
            path = f"/{resource}/{created.json()['id']}"
            assert (await client.get(path)).status_code == 200
            updated = await client.put(path, json=data | changes)
            assert updated.status_code == 200
            for key, value in changes.items():
                assert updated.json()[key] == value
            assert (await client.delete(path)).status_code == 204
            assert (await client.get(path)).status_code == 404


def test_worker_retries_transient_database_error():
    temporary = OperationalError("SELECT ...", {}, OSError("database unavailable"))
    with patch.object(KpiService, "calculate_for_month", side_effect=[temporary, {"cost": 70}]) as calculate:
        result = recalculate_kpi.apply(args=("2026-01",))

    assert result.get() == {"cost": "70"}
    assert calculate.call_count == 2


@pytest.mark.asyncio
async def test_month_import_replays_and_rolls_back_conflicting_batches(uow):
    month = DATA["month"]
    path = f"/sales/import/{month}"
    first = DATA | {"external_id": "sale-001"}
    second = DATA | {"external_id": "sale-002"}
    with patch("src.api.main.UnitOfWork", return_value=uow):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            batch = await client.post(path, json=[second, first])
            assert batch.status_code == 200
            assert [item["external_id"] for item in batch.json()] == ["sale-002", "sale-001"]
            assert (await client.post(path, json=[second, first])).json() == batch.json()
            assert (await client.post(path, json=[first, first])).status_code == 422
            assert (await client.post("/sales/import/2026-02", json=[first])).status_code == 422
            conflict = await client.post(path, json=[
                DATA | {"external_id": "sale-000"},
                first | {"cost": 60},
            ])
            assert conflict.status_code == 409
            assert len((await client.get("/sales", params={"month": month})).json()) == 2
    assert KpiService(uow).calculate_for_month(month)["revenue"] == 200


@pytest.mark.asyncio
async def test_delete_manager_preserves_deal_without_orders(uow):
    with uow:
        deal = Sale(
            deal_id="open-001", status="open", sale_date=date(2026, 1, 3),
            department="sales", revenue=0, cost=0, orders_count=0, manager_id=1, product_id=1,
        )
        uow.sales.add(deal)
        uow.session.flush()
        deal_id = deal.id
    with patch("src.api.main.UnitOfWork", return_value=uow):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            assert (await client.delete("/managers/1")).status_code == 204
            assert (await client.get("/managers/1")).status_code == 404
    with uow:
        assert uow.sales.require(deal_id).manager_id is None
