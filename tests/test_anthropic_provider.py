"""Anthropic-Anbindung mit gemocktem SDK-Client – es werden keine echten API-Aufrufe gemacht."""

from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx
import pytest

from app.llm.anthropic_provider import AnthropicLLMClient
from app.llm.base import LLMRefusedError, LLMUnavailableError


def _response(stop_reason="end_turn", text='{"a": 1}'):
    return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    client = AnthropicLLMClient(model="claude-opus-5-5", timeout_seconds=5)
    client._client = mock.MagicMock()
    return client


def test_request_uses_json_schema_output(provider):
    provider._client.beta.messages.create.return_value = _response()
    assert provider.generate_json("system", [{"role": "user", "content": "x"}], {"type": "object"}) == '{"a": 1}'

    kwargs = provider._client.beta.messages.create.call_args.kwargs
    assert kwargs["model"] == "claude-opus-5-5"
    assert kwargs["output_config"] == {"format": {"type": "json_schema", "schema": {"type": "object"}}}
    assert "temperature" not in kwargs  # wird vom Modell nicht mehr akzeptiert


def test_refusal_raises_refused(provider):
    provider._client.beta.messages.create.return_value = _response(stop_reason="refusal", text="")
    with pytest.raises(LLMRefusedError):
        provider.generate_json("s", [], {})


def test_connection_error_maps_to_unavailable(provider):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    provider._client.beta.messages.create.side_effect = anthropic.APIConnectionError(request=request)
    with pytest.raises(LLMUnavailableError):
        provider.generate_json("s", [], {})
