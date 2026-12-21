import anthropic

from app.llm.base import LLMClient, LLMRefusedError, LLMUnavailableError

# Lehnt das Modell eine Anfrage ab, beantwortet die API sie serverseitig mit einem Ersatzmodell.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicLLMClient(LLMClient):
    def __init__(self, model: str, timeout_seconds: float, api_key: str | None = None):
        # Der API-Key kommt aus ANTHROPIC_API_KEY (.env oder Umgebung), nie aus dem Code.
        # Wiederholungen steuert der Extraktionsservice selbst, daher max_retries=0.
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout_seconds, max_retries=0)
        self._model = model
        self.model_version = model

    def generate_json(self, system: str, messages: list[dict], schema: dict) -> str:
        try:
            response = self._client.beta.messages.create(
                model=self._model,
                max_tokens=4000,
                system=system,
                messages=messages,
                output_config={"format": {"type": "json_schema", "schema": schema}},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError) as exc:
            # APIConnectionError umfasst auch Timeouts; InternalServerError umfasst 5xx und 529 (overloaded).
            raise LLMUnavailableError(type(exc).__name__) from exc

        if response.stop_reason == "refusal":
            raise LLMRefusedError("model refused the request")
        if response.stop_reason == "max_tokens":
            raise LLMUnavailableError("response truncated (max_tokens)")
        # Mit dem Server-Fallback kann ein anderes Modell geantwortet haben: das tatsächliche festhalten (B-08).
        self.model_version = getattr(response, "model", None) or self._model
        self.last_usage = getattr(response, "usage", None)  # für die Kostenmessung (NFR-11)
        text = next((block.text for block in response.content if block.type == "text"), None)
        if text is None:  # sonst StopIteration → internal_error (B-07)
            raise LLMUnavailableError("response without text block")
        return text
