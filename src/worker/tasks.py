from sqlalchemy.exc import OperationalError
from src.worker.celery_app import celery_app
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


@celery_app.task(autoretry_for=(OperationalError,), retry_kwargs={"max_retries": 3},
                 retry_backoff=10)
def recalculate_kpi(month):
    metrics = KpiService(UnitOfWork()).calculate_for_month(month)
    return {key: str(value) for key, value in metrics.items()}
