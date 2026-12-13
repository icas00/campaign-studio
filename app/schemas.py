"""Request and response models. Pydantic validates both user input and LLM output."""

from typing import Literal

from pydantic import BaseModel, Field

Platform = Literal["twitter", "instagram", "linkedin"]


class BrandBrief(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=80, examples=["MobiZ10"])
    description: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        examples=["A flagship smartphone with a 200MP camera and 2-day battery life."],
    )
    audience: str = Field("general consumers", max_length=200)
    tone: str = Field("friendly and exciting", max_length=100)
    platforms: list[Platform] = Field(default_factory=lambda: ["twitter", "instagram"], min_length=1)


class Usage(BaseModel):
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0


class EvalCheck(BaseModel):
    name: str
    passed: bool
    detail: str = ""


class SocialPost(BaseModel):
    platform: Platform
    text: str = Field(..., min_length=1)
    hashtags: list[str] = Field(default_factory=list)
    checks: list[EvalCheck] = Field(default_factory=list)


class SocialPostsResponse(BaseModel):
    posts: list[SocialPost]
    score: float
    usage: Usage


class ImageRequest(BaseModel):
    brief: BrandBrief
    style: Literal["photo-realistic", "flat illustration", "3d render"] = "photo-realistic"
    scene: str = Field("on a clean, bright studio surface", max_length=300)


class ImageResponse(BaseModel):
    prompt_used: str
    image_data_url: str
    usage: Usage


class LandingPageResponse(BaseModel):
    html: str
    checks: list[EvalCheck]
    score: float
    usage: Usage


class CampaignResponse(BaseModel):
    social: SocialPostsResponse
    image: ImageResponse
    landing_page: LandingPageResponse
