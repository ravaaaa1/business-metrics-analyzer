from fastapi import APIRouter, BackgroundTasks
from src.schemas.sale import Month
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork

router = APIRouter()


def recalculate_local(month):
    KpiService(UnitOfWork()).calculate_for_month(month)


@router.post("/kpi/recalculate/{month}", status_code=202)
def recalculate(month: Month, background: BackgroundTasks):
    background.add_task(recalculate_local, month)
    return {"status": "accepted"}
