"""Provider interface. Every model backend implements the same two methods."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChatResult:
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0


@dataclass
class ImageResult:
    data: bytes
    mime_type: str
    model: str
    latency_ms: int = 0


class ProviderError(RuntimeError):
    """Raised when a model backend fails or returns something unusable."""


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        *,
        max_tokens: int = 800,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> ChatResult: ...

    async def generate_image(self, prompt: str, size: str = "1024x1024") -> ImageResult:
        raise ProviderError(f"Provider '{self.name}' does not support image generation")
