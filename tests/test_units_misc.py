"""Unit-Tests für Hilfsbausteine: Provider-Auswahl, Key-Skript, Aufräumen hängender Jobs."""

from datetime import timedelta

import pytest

from app.config import get_settings
from app.db import SessionLocal
from app.llm.factory import get_llm_client
from app.llm.fake import FakeLLMClient
from app.models import ApiKey, Document, Job, utcnow
from app.services.job_errors import message_for
from app.services.processing import expire_stale_jobs
from scripts import manage_keys


@pytest.fixture
def settings(monkeypatch):
    s = get_settings()
    original = s.llm_provider
    yield s
    s.llm_provider = original


def test_factory_returns_fake_provider(settings):
    settings.llm_provider = "fake"
    assert isinstance(get_llm_client(), FakeLLMClient)


def test_factory_rejects_unknown_provider(settings):
    settings.llm_provider = "gpt"
    with pytest.raises(ValueError, match="Unknown LLM_PROVIDER"):
        get_llm_client()


def test_every_job_error_code_has_a_message():
    for code in ["extraction_invalid", "llm_unavailable", "llm_refused", "timeout", "unreadable_document", "internal_error"]:
        assert message_for(code) != message_for("unknown-code")


def test_manage_keys_create_and_revoke(capsys):
    manage_keys.create("demo")
    out = capsys.readouterr().out
    key_id = out.split("id:")[1].split()[0]
    raw = out.split("key:")[1].split()[0]
    assert raw.startswith("dpa_")
    with SessionLocal() as session:
        assert session.get(ApiKey, key_id).key_hash != raw  # nur Hash gespeichert (US-10 AK3)

    manage_keys.revoke(key_id)
    with SessionLocal() as session:
        assert session.get(ApiKey, key_id).revoked_at is not None
    manage_keys.list_keys()
    assert "revoked" in capsys.readouterr().out


def test_manage_keys_revoke_unknown_id_exits():
    with pytest.raises(SystemExit):
        manage_keys.revoke("does-not-exist")


def _job(session, started_seconds_ago: int, status: str = "processing") -> str:
    key = ApiKey(key_hash=str(started_seconds_ago) + status, label="x")
    session.add(key)
    session.flush()
    doc = Document(owner_api_key_id=key.id, file_name="a.pdf", file_path="/nope", checksum="0", page_count=1)
    session.add(doc)
    session.flush()
    job = Job(document_id=doc.id, status=status, started_at=utcnow() - timedelta(seconds=started_seconds_ago))
    session.add(job)
    session.flush()
    return job.id


def test_worker_startup_expires_only_stale_processing_jobs():
    # NFR-07 / US-03 AK3: nach Worker-Neustart
    with SessionLocal() as session:
        stale = _job(session, 500)
        fresh = _job(session, 10)
        done = _job(session, 500, status="done")
        session.commit()

    assert expire_stale_jobs() == 1
    with SessionLocal() as session:
        assert (session.get(Job, stale).status, session.get(Job, stale).error_code) == ("failed", "timeout")
        assert session.get(Job, fresh).status == "processing"
        assert session.get(Job, done).status == "done"


def test_factory_passes_api_key_from_settings(settings, monkeypatch):
    # B-09: Key stand nur in .env (Settings), das SDK las aber nur die Umgebungsvariable.
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    settings.llm_provider, settings.anthropic_api_key = "anthropic", "sk-test-from-settings"
    try:
        client = get_llm_client()
    finally:
        settings.anthropic_api_key = None
    assert client._client.api_key == "sk-test-from-settings"
