from fastapi import APIRouter
from src.schemas.sale import Month
from src.worker.tasks import recalculate_kpi
from src.worker.celery_app import celery_app

router = APIRouter()


@router.post("/kpi/recalculate/{month}", status_code=202)
def recalculate(month: Month):
    return {"task_id": recalculate_kpi.delay(month).id}


@router.get("/tasks/{task_id}")
def status(task_id: str):
    task = celery_app.AsyncResult(task_id)
    return {"status": task.state, "result": task.result if task.successful() else None}
