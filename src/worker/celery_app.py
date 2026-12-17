import os
from celery import Celery

celery_app = Celery("bma", broker=os.getenv("BROKER_URL", "redis://localhost:6379/0"),
                    backend=os.getenv("RESULT_BACKEND", "redis://localhost:6379/1"),
                    include=["src.worker.tasks"])
celery_app.conf.update(task_acks_late=True, task_reject_on_worker_lost=True,
                       task_track_started=True, broker_connection_retry_on_startup=True)
