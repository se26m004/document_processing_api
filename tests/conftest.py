import os
import tempfile

# Testumgebung festlegen, bevor die App (und damit die Engine) importiert wird.
_TMP = tempfile.mkdtemp(prefix="dpa-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["STORAGE_DIR"] = f"{_TMP}/documents"
os.environ["LLM_PROVIDER"] = "fake"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth import generate_key, hash_key  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.llm.fake import FakeLLMClient  # noqa: E402
from app.main import app  # noqa: E402
from app.models import ApiKey  # noqa: E402
from app.queue import get_enqueuer  # noqa: E402
from app.services.processing import run_job  # noqa: E402
from scripts.make_sample_invoice import SAMPLE_INVOICE, build_pdf  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


class Worker:
    """Ersetzt Celery im Test: Jobs werden gesammelt und auf Wunsch synchron verarbeitet."""

    def __init__(self):
        self.llm = FakeLLMClient()
        self.auto_run = True
        self.queued: list[str] = []

    def enqueue(self, job_id: str) -> None:
        self.queued.append(job_id)
        if self.auto_run:
            self.run(job_id)

    def run(self, job_id: str) -> None:
        run_job(job_id, self.llm)


@pytest.fixture
def worker():
    w = Worker()
    app.dependency_overrides[get_enqueuer] = lambda: w.enqueue
    yield w
    app.dependency_overrides.clear()


@pytest.fixture
def client(worker):
    with TestClient(app) as c:
        yield c


def _create_key(label: str) -> dict:
    raw = generate_key()
    with SessionLocal() as session:
        session.add(ApiKey(key_hash=hash_key(raw), label=label))
        session.commit()
    return {"X-API-Key": raw}


@pytest.fixture
def auth():
    return _create_key("tests")


@pytest.fixture
def other_auth():
    return _create_key("other")


@pytest.fixture
def invoice_pdf() -> bytes:
    return build_pdf([SAMPLE_INVOICE])


def upload(client, headers, data: bytes, name: str = "invoice.pdf"):
    return client.post("/v1/documents", files={"file": (name, data, "application/pdf")}, headers=headers)
