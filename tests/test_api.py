"""End-to-end API tests using the offline mock provider (no API keys needed)."""

import json
import os

os.environ["TEXT_PROVIDER"] = "mock"
os.environ["IMAGE_PROVIDER"] = "mock"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402
from app.providers.base import ChatResult  # noqa: E402
from app.providers.mock import MockProvider  # noqa: E402

get_settings.cache_clear()
client = TestClient(app)

BRIEF = {
    "product_name": "MobiZ10",
    "description": "A flagship smartphone with a 200MP camera.",
    "audience": "young professionals",
    "tone": "exciting",
    "platforms": ["twitter", "instagram"],
}


def test_health():
    assert client.get("/api/health").json()["status"] == "ok"


def test_index_page_served():
    r = client.get("/")
    assert r.status_code == 200 and "GenAI Campaign Studio" in r.text


def test_social_posts():
    r = client.post("/api/social", json=BRIEF)
    assert r.status_code == 200
    body = r.json()
    assert [p["platform"] for p in body["posts"]] == ["twitter", "instagram"]
    assert all("MobiZ10" in p["text"] for p in body["posts"])
    assert 0 <= body["score"] <= 1
    assert body["usage"]["provider"] == "mock"


def test_image():
    r = client.post("/api/image", json={"brief": BRIEF, "style": "photo-realistic"})
    assert r.status_code == 200
    body = r.json()
    assert body["image_data_url"].startswith("data:image/")
    assert "MobiZ10" in body["prompt_used"] and "DSLR" in body["prompt_used"]


def test_landing_page():
    r = client.post("/api/landing-page", json=BRIEF)
    assert r.status_code == 200
    body = r.json()
    assert body["html"].lower().startswith("<!doctype html")
    assert body["score"] == 1.0


def test_full_campaign():
    r = client.post("/api/campaign", json=BRIEF)
    assert r.status_code == 200
    assert set(r.json()) == {"social", "image", "landing_page"}


def test_invalid_brief_rejected():
    r = client.post("/api/social", json={**BRIEF, "description": "short", "platforms": ["myspace"]})
    assert r.status_code == 422


def test_retry_recovers_from_invalid_json(monkeypatch):
    """The first model reply is broken JSON; the service should retry and succeed."""
    calls = {"n": 0}
    original = MockProvider.chat

    async def flaky_chat(self, messages, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return ChatResult(text="Sorry, here is the post: {not json", model="mock-1")
        return await original(self, messages, **kwargs)

    monkeypatch.setattr(MockProvider, "chat", flaky_chat)
    r = client.post("/api/social", json=BRIEF)
    assert r.status_code == 200
    assert calls["n"] == 2


def test_gives_up_after_max_retries(monkeypatch):
    async def always_broken(self, messages, **kwargs):
        return ChatResult(text="no json here", model="mock-1")

    monkeypatch.setattr(MockProvider, "chat", always_broken)
    r = client.post("/api/social", json=BRIEF)
    assert r.status_code == 502
