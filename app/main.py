"""FastAPI entry point. Run with: uvicorn app.main:app --reload"""

import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import services
from app.config import Settings, get_settings
from app.providers.base import ProviderError
from app.schemas import (
    BrandBrief,
    CampaignResponse,
    ImageRequest,
    ImageResponse,
    LandingPageResponse,
    SocialPostsResponse,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="GenAI Campaign Studio",
    description="Generate and auto-evaluate social posts, product images and landing pages with IBM watsonx.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


async def _run(coro):
    try:
        return await coro
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health(settings: Settings = Depends(get_settings)):
    return {"status": "ok", "text_provider": settings.text_provider, "image_provider": settings.image_provider}


@app.post("/api/social", response_model=SocialPostsResponse)
async def social(brief: BrandBrief, settings: Settings = Depends(get_settings)):
    return await _run(services.generate_social_posts(brief, settings))


@app.post("/api/image", response_model=ImageResponse)
async def image(req: ImageRequest, settings: Settings = Depends(get_settings)):
    return await _run(services.generate_image(req, settings))


@app.post("/api/landing-page", response_model=LandingPageResponse)
async def landing_page(brief: BrandBrief, settings: Settings = Depends(get_settings)):
    return await _run(services.generate_landing_page(brief, settings))


@app.post("/api/campaign", response_model=CampaignResponse)
async def campaign(brief: BrandBrief, settings: Settings = Depends(get_settings)):
    return await _run(services.generate_campaign(brief, settings))
