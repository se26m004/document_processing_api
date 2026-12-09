from abc import ABC, abstractmethod


class LLMUnavailableError(Exception):
    """Technischer Fehler beim LLM-Anbieter (Netzwerk, 5xx, Rate Limit, Timeout)."""


class LLMRefusedError(Exception):
    """Das Modell hat die Anfrage abgelehnt (stop_reason "refusal")."""


class LLMClient(ABC):
    """Schnittstelle zum LLM-Anbieter. Der Rest der Anwendung kennt nur diese Klasse."""

    model_version: str

    @abstractmethod
    def generate_json(self, system: str, messages: list[dict], schema: dict) -> str:
        """Schickt die Nachrichten an das Modell und gibt dessen Antwort als JSON-Text zurück."""
