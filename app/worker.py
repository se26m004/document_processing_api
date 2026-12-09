import logging

from celery import Celery

from app.config import get_settings
from app.db import init_db
from app.llm.factory import get_llm_client
from app.services.processing import run_job

settings = get_settings()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

celery_app = Celery("document_processing", broker=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # Auftrag bleibt in der Queue, bis er abgeschlossen ist
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)

init_db()


@celery_app.task(name="process_document")
def process_document(job_id: str) -> None:
    run_job(job_id, get_llm_client())
