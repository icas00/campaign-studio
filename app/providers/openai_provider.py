"""OpenAI provider, used for image generation and optionally as a text backend."""

import base64
import time

import httpx

from app.config import Settings
from app.providers.base import ChatResult, ImageResult, LLMProvider, ProviderError

BASE_URL = "https://api.openai.com/v1"


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, settings: Settings):
        if not settings.openai_api_key:
            raise ProviderError("OPENAI_API_KEY must be set")
        self.s = settings
        self.headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

    async def chat(self, messages, *, max_tokens=800, temperature=0.7, json_mode=False) -> ChatResult:
        payload = {
            "model": self.s.openai_text_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.s.request_timeout_s) as client:
            resp = await client.post(f"{BASE_URL}/chat/completions", json=payload, headers=self.headers)
        if resp.status_code != 200:
            raise ProviderError(f"OpenAI error ({resp.status_code}): {resp.text[:300]}")
        body = resp.json()
        usage = body.get("usage", {})
        return ChatResult(
            text=body["choices"][0]["message"]["content"],
            model=self.s.openai_text_model,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            latency_ms=int((time.perf_counter() - start) * 1000),
        )

    async def generate_image(self, prompt: str, size: str = "1024x1024") -> ImageResult:
        payload = {"model": self.s.openai_image_model, "prompt": prompt, "size": size, "n": 1}
        # DALL-E models need an explicit base64 format; gpt-image models always return base64
        if self.s.openai_image_model.startswith("dall-e"):
            payload["response_format"] = "b64_json"
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=max(self.s.request_timeout_s, 120)) as client:
            resp = await client.post(f"{BASE_URL}/images/generations", json=payload, headers=self.headers)
        if resp.status_code != 200:
            raise ProviderError(f"OpenAI image error ({resp.status_code}): {resp.text[:300]}")
        b64 = resp.json()["data"][0]["b64_json"]
        return ImageResult(
            data=base64.b64decode(b64),
            mime_type="image/png",
            model=self.s.openai_image_model,
            latency_ms=int((time.perf_counter() - start) * 1000),
        )
