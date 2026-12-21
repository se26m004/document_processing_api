from app.config import get_settings
from app.llm.base import LLMClient


def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "anthropic":
        from app.llm.anthropic_provider import AnthropicLLMClient

        return AnthropicLLMClient(settings.llm_model, settings.llm_timeout_seconds, settings.anthropic_api_key)
    if settings.llm_provider == "fake":
        from app.llm.fake import FakeLLMClient

        return FakeLLMClient()
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.llm_provider}")
