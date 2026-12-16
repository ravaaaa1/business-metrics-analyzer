from unittest.mock import patch
import httpx
import pytest
from celery.contrib.testing.worker import start_worker
from celery import Celery
from src.api.main import app, sales
from src.services.sale_service import SaleService
from src.services.kpi_service import KpiService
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


def test_worker_result(uow):
    test_app = Celery("test", broker="memory://", backend="cache+memory://", set_as_current=False)
    task = test_app.task(recalculate_kpi.run, name="test.recalculate")
    with patch("src.worker.tasks.UnitOfWork", return_value=uow):
        with start_worker(test_app, pool="solo", perform_ping_check=False):
            result = task.delay("2026-02")
            assert result.get(timeout=8)["profitability"] == "0.00"
            assert result.state == "SUCCESS"
