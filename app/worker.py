import logging

from celery import Celery
from celery.signals import after_setup_logger, worker_ready

from app.config import get_settings
from app.db import init_db
from app.llm.factory import get_llm_client
from app.services.processing import expire_stale_jobs, run_job

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery("document_processing", broker=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # Auftrag bleibt in der Queue, bis er abgeschlossen ist
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_soft_time_limit=settings.job_timeout_seconds,  # löst SoftTimeLimitExceeded im Task aus
    task_time_limit=settings.job_timeout_seconds + 30,  # harte Grenze, falls der Task nicht reagiert
)


@after_setup_logger.connect
def _app_log_level(logger, **_) -> None:
    logging.getLogger("app").setLevel(logging.INFO)


@worker_ready.connect
def _on_worker_ready(**_) -> None:
    init_db()
    expired = expire_stale_jobs()
    if expired:
        logger.warning("expired %d stale jobs on startup", expired)


@celery_app.task(name="process_document")
def process_document(job_id: str) -> None:
    run_job(job_id, get_llm_client())
