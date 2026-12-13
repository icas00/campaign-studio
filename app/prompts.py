"""Prompt templates. Kept in one place so they can be versioned and tested.

Techniques used (from the IBM Gen AI course):
- role/system prompting to set the persona
- structured context (labelled fields) instead of free text
- explicit output format (JSON schema / single HTML file)
- explicit constraints (length limits, hashtag counts, CTA)
"""

from app.schemas import BrandBrief

PROMPT_VERSION = "v1"

PLATFORM_RULES = {
    "twitter": "max 280 characters INCLUDING hashtags, 2-3 hashtags, punchy hook",
    "instagram": "120-300 words max, 3-8 hashtags, emojis allowed, end with a call to action",
    "linkedin": "professional tone, 80-200 words, 2-4 hashtags, end with a call to action",
}

SOCIAL_SYSTEM = (
    "You are a senior social media copywriter. You write accurate, engaging posts "
    "that only use facts present in the brief. Never invent prices, dates or specs. "
    "Always respond with valid JSON and nothing else."
)


def brief_block(brief: BrandBrief) -> str:
    return (
        f"Product: {brief.product_name}\n"
        f"Description: {brief.description}\n"
        f"Audience: {brief.audience}\n"
        f"Tone: {brief.tone}\n"
        f"Platforms: {', '.join(brief.platforms)}"
    )


def social_prompt(brief: BrandBrief) -> str:
    rules = "\n".join(f"- {p}: {PLATFORM_RULES[p]}" for p in brief.platforms)
    return f"""Write one launch post for each platform below.

{brief_block(brief)}

Platform rules:
{rules}

Every post must mention "{brief.product_name}" and include a clear call to action.
Put hashtags ONLY in the "hashtags" array, not inside "text".

Return JSON exactly in this shape:
{{"posts": [{{"platform": "twitter", "text": "...", "hashtags": ["#Example"]}}]}}"""


CODE_SYSTEM = (
    "You are an expert front-end developer. You write clean, accessible, responsive "
    "HTML with embedded CSS. Output a single complete HTML file inside one ```html code block."
)


def landing_page_prompt(brief: BrandBrief) -> str:
    return f"""Create a single-file landing page for this product launch.

{brief_block(brief)}

Requirements:
- One self-contained HTML file with embedded <style>; no external CSS, JS or image URLs
- <meta name="viewport"> for mobile, a <title>, and exactly one <h1> containing the product name
- Sections: hero with a call-to-action button, 3 feature cards, a sign-up section, footer
- Modern look that matches the tone, good color contrast, semantic HTML"""


def image_prompt(brief: BrandBrief, style: str, scene: str) -> str:
    # Image models respond best to concrete visual detail: subject, setting, lighting, camera, mood
    camera = (
        "shot on a DSLR, 50mm lens, shallow depth of field, soft natural lighting, high detail"
        if style == "photo-realistic"
        else "clean composition, soft lighting, high detail"
    )
    return (
        f"Product: {brief.product_name}\n"
        f"A {style} marketing image of {brief.product_name}, {brief.description.rstrip('.')}. "
        f"The product is shown {scene}. Mood: {brief.tone}, appealing to {brief.audience}. "
        f"{camera}. No text, no watermarks, no logos other than the product."
    )
