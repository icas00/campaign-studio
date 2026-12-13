"""Business logic: prompt the model, parse and validate output, retry on bad output, evaluate."""

import asyncio
import base64
import json
import logging
import re

from pydantic import ValidationError

from app import evals, prompts
from app.config import Settings
from app.providers import get_image_provider, get_text_provider
from app.providers.base import ChatResult, LLMProvider, ProviderError
from app.schemas import (
    BrandBrief,
    CampaignResponse,
    ImageRequest,
    ImageResponse,
    LandingPageResponse,
    SocialPost,
    SocialPostsResponse,
    Usage,
)

log = logging.getLogger("campaign")


def _usage(provider: LLMProvider, results: list[ChatResult]) -> Usage:
    return Usage(
        provider=provider.name,
        model=results[-1].model,
        input_tokens=sum(r.input_tokens for r in results),
        output_tokens=sum(r.output_tokens for r in results),
        latency_ms=sum(r.latency_ms for r in results),
    )


def extract_json(text: str) -> dict:
    """Pull a JSON object out of model text, tolerating code fences and chatter around it."""
    text = re.sub(r"```(?:json)?", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in model output")
    return json.loads(text[start : end + 1])


def extract_html(text: str) -> str:
    match = re.search(r"```(?:html)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    html = match.group(1) if match else text
    return html.strip()


def _normalize_hashtags(tags: list[str]) -> list[str]:
    out = []
    for t in tags:
        t = re.sub(r"[^\w#]", "", t.strip())
        if t and not t.startswith("#"):
            t = "#" + t
        if t and t not in out:
            out.append(t)
    return out


async def generate_social_posts(brief: BrandBrief, settings: Settings) -> SocialPostsResponse:
    provider = get_text_provider(settings)
    messages = [
        {"role": "system", "content": prompts.SOCIAL_SYSTEM},
        {"role": "user", "content": prompts.social_prompt(brief)},
    ]
    results: list[ChatResult] = []

    # Retry loop: if the model returns invalid JSON, show it the error and ask again
    for attempt in range(settings.max_retries + 1):
        result = await provider.chat(messages, max_tokens=1200, temperature=0.8, json_mode=True)
        results.append(result)
        try:
            data = extract_json(result.text)
            posts = [SocialPost(**p) for p in data["posts"]]
            break
        except (ValueError, KeyError, TypeError, ValidationError) as exc:
            log.warning("Invalid social JSON on attempt %d: %s", attempt + 1, exc)
            messages += [
                {"role": "assistant", "content": result.text},
                {"role": "user", "content": f"That was not valid. Error: {exc}. Return ONLY the JSON object."},
            ]
    else:
        raise ProviderError("Model did not return valid JSON after retries")

    posts = [p for p in posts if p.platform in brief.platforms]
    for p in posts:
        p.hashtags = _normalize_hashtags(p.hashtags)
        p.checks = evals.check_social_post(p, brief.product_name)

    all_checks = [c for p in posts for c in p.checks]
    return SocialPostsResponse(posts=posts, score=evals.score(all_checks), usage=_usage(provider, results))


async def generate_landing_page(brief: BrandBrief, settings: Settings) -> LandingPageResponse:
    provider = get_text_provider(settings)
    messages = [
        {"role": "system", "content": prompts.CODE_SYSTEM},
        {"role": "user", "content": prompts.landing_page_prompt(brief)},
    ]
    result = await provider.chat(messages, max_tokens=3000, temperature=0.4)
    html = extract_html(result.text)
    checks = evals.check_landing_page(html, brief.product_name)
    return LandingPageResponse(html=html, checks=checks, score=evals.score(checks), usage=_usage(provider, [result]))


async def generate_image(req: ImageRequest, settings: Settings) -> ImageResponse:
    provider = get_image_provider(settings)
    prompt = prompts.image_prompt(req.brief, req.style, req.scene)
    result = await provider.generate_image(prompt)
    data_url = f"data:{result.mime_type};base64,{base64.b64encode(result.data).decode()}"
    usage = Usage(provider=provider.name, model=result.model, latency_ms=result.latency_ms)
    return ImageResponse(prompt_used=prompt, image_data_url=data_url, usage=usage)


async def generate_campaign(brief: BrandBrief, settings: Settings) -> CampaignResponse:
    # The three generations are independent, so run them concurrently
    social, image, page = await asyncio.gather(
        generate_social_posts(brief, settings),
        generate_image(ImageRequest(brief=brief), settings),
        generate_landing_page(brief, settings),
    )
    return CampaignResponse(social=social, image=image, landing_page=page)
