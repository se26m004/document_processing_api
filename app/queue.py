from collections.abc import Callable


def enqueue_job(job_id: str) -> None:
    from app.worker import process_document

    process_document.delay(job_id)


def get_enqueuer() -> Callable[[str], None]:
    """Als FastAPI-Dependency austauschbar, damit Tests ohne Redis laufen."""
    return enqueue_job
