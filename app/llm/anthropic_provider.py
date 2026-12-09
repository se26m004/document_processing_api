import anthropic

from app.llm.base import LLMClient, LLMUnavailableError


class AnthropicLLMClient(LLMClient):
    def __init__(self, model: str, timeout_seconds: float):
        # Der API-Key kommt aus ANTHROPIC_API_KEY (Umgebung), nicht aus dem Code.
        self._client = anthropic.Anthropic(timeout=timeout_seconds, max_retries=0)
        self._model = model
        self.model_version = model

    def generate_json(self, system: str, messages: list[dict], schema: dict) -> str:
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=4000,
                system=system,
                messages=messages,
                output_config={"format": {"type": "json_schema", "schema": schema}},
            )
        except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError) as exc:
            raise LLMUnavailableError(str(exc)) from exc
        return next(block.text for block in response.content if block.type == "text")
