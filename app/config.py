"""Runtime configuration loaded from environment variables (.env supported)."""

import os
from dataclasses import dataclass
from functools import lru_cache

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass


@dataclass(frozen=True)
class Settings:
    # Which backend generates text/code: "watsonx", "openai" or "mock"
    text_provider: str = os.getenv("TEXT_PROVIDER", "mock").lower()
    # Which backend generates images: "openai" or "mock"
    image_provider: str = os.getenv("IMAGE_PROVIDER", "mock").lower()

    # IBM watsonx.ai
    watsonx_api_key: str = os.getenv("WATSONX_API_KEY", "")
    watsonx_project_id: str = os.getenv("WATSONX_PROJECT_ID", "")
    watsonx_url: str = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
    watsonx_model: str = os.getenv("WATSONX_MODEL", "ibm/granite-3-8b-instruct")
    watsonx_api_version: str = os.getenv("WATSONX_API_VERSION", "2024-10-08")

    # OpenAI (optional, used for images or as an alternative text backend)
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_text_model: str = os.getenv("OPENAI_TEXT_MODEL", "gpt-4o-mini")
    openai_image_model: str = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")

    request_timeout_s: float = float(os.getenv("REQUEST_TIMEOUT_S", "60"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "2"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
