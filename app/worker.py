import logging

from celery import Celery
from celery.signals import worker_ready

from app.config import get_settings
from app.db import init_db
from app.llm.factory import get_llm_client
from app.services.processing import expire_stale_jobs, run_job

settings = get_settings()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

celery_app = Celery("document_processing", broker=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # Auftrag bleibt in der Queue, bis er abgeschlossen ist
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_soft_time_limit=settings.job_timeout_seconds,  # löst SoftTimeLimitExceeded im Task aus
    task_time_limit=settings.job_timeout_seconds + 30,  # harte Grenze, falls der Task nicht reagiert
)

init_db()


@celery_app.task(name="process_document")
def process_document(job_id: str) -> None:
    run_job(job_id, get_llm_client())


@worker_ready.connect
def _cleanup_on_start(**_) -> None:
    expired = expire_stale_jobs()
    if expired:
        logging.getLogger(__name__).warning("expired %d stale jobs on startup", expired)
