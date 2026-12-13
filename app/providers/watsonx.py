"""IBM watsonx.ai provider (Granite and other foundation models) over the REST API.

Auth flow: exchange the IBM Cloud API key for an IAM bearer token, cache it,
then call the watsonx.ai chat endpoint.
"""

import time

import httpx

from app.config import Settings
from app.providers.base import ChatResult, LLMProvider, ProviderError

IAM_URL = "https://iam.cloud.ibm.com/identity/token"


class WatsonxProvider(LLMProvider):
    name = "watsonx"

    def __init__(self, settings: Settings):
        if not settings.watsonx_api_key or not settings.watsonx_project_id:
            raise ProviderError("WATSONX_API_KEY and WATSONX_PROJECT_ID must be set")
        self.s = settings
        self._token: str | None = None
        self._token_expiry: float = 0.0

    async def _get_token(self, client: httpx.AsyncClient) -> str:
        # Reuse the token until 60s before it expires
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        resp = await client.post(
            IAM_URL,
            data={
                "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
                "apikey": self.s.watsonx_api_key,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if resp.status_code != 200:
            raise ProviderError(f"IBM IAM auth failed ({resp.status_code}): {resp.text[:200]}")
        body = resp.json()
        self._token = body["access_token"]
        self._token_expiry = float(body.get("expiration", time.time() + 3600))
        return self._token

    async def chat(self, messages, *, max_tokens=800, temperature=0.7, json_mode=False) -> ChatResult:
        url = f"{self.s.watsonx_url}/ml/v1/text/chat?version={self.s.watsonx_api_version}"
        payload = {
            "model_id": self.s.watsonx_model,
            "project_id": self.s.watsonx_project_id,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.s.request_timeout_s) as client:
            token = await self._get_token(client)
            resp = await client.post(url, json=payload, headers={"Authorization": f"Bearer {token}"})
        if resp.status_code != 200:
            raise ProviderError(f"watsonx error ({resp.status_code}): {resp.text[:300]}")
        body = resp.json()
        try:
            text = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Unexpected watsonx response: {str(body)[:300]}") from exc
        usage = body.get("usage", {})
        return ChatResult(
            text=text,
            model=self.s.watsonx_model,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            latency_ms=int((time.perf_counter() - start) * 1000),
        )
