"""Provider factory: picks a backend from config."""

from app.config import Settings
from app.providers.base import LLMProvider, ProviderError
from app.providers.mock import MockProvider


def _build(name: str, settings: Settings) -> LLMProvider:
    if name == "watsonx":
        from app.providers.watsonx import WatsonxProvider

        return WatsonxProvider(settings)
    if name == "openai":
        from app.providers.openai_provider import OpenAIProvider

        return OpenAIProvider(settings)
    if name == "mock":
        return MockProvider()
    raise ProviderError(f"Unknown provider '{name}'")


def get_text_provider(settings: Settings) -> LLMProvider:
    return _build(settings.text_provider, settings)


def get_image_provider(settings: Settings) -> LLMProvider:
    return _build(settings.image_provider, settings)
