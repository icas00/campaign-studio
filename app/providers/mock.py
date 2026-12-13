"""Offline provider so the app, UI and tests run without any API key.

It reads the structured fields the prompt templates embed (Product:, Platforms:)
and returns deterministic, realistic-looking output.
"""

import json
import re

from app.providers.base import ChatResult, ImageResult, LLMProvider


def _field(prompt: str, name: str, default: str) -> str:
    match = re.search(rf"^{name}:\s*(.+)$", prompt, re.MULTILINE)
    return match.group(1).strip() if match else default


class MockProvider(LLMProvider):
    name = "mock"

    async def chat(self, messages, *, max_tokens=800, temperature=0.7, json_mode=False) -> ChatResult:
        prompt = messages[-1]["content"]
        product = _field(prompt, "Product", "Our Product")

        if json_mode:
            platforms = [p.strip() for p in _field(prompt, "Platforms", "twitter").split(",")]
            samples = {
                "twitter": f"Meet {product}: built to change the way you work and play. Launching this month. Ready? Pre-order now!",
                "instagram": (
                    f"Something big is coming. {product} is here to raise the bar, and we can't wait "
                    "for you to see it. Tap the link in bio to be first in line!"
                ),
                "linkedin": (
                    f"Today we're proud to introduce {product}. Our team spent months listening to customers, "
                    "and this launch is the result. Learn more about what it can do for you."
                ),
            }
            posts = [
                {"platform": p, "text": samples.get(p, samples["twitter"]), "hashtags": [f"#{product.replace(' ', '')}", "#Launch", "#Innovation"]}
                for p in platforms
            ]
            text = json.dumps({"posts": posts})
        else:
            text = f"""```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{product}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 0; color: #1f2937; }}
    header {{ background: #1d4ed8; color: white; padding: 64px 24px; text-align: center; }}
    section {{ max-width: 900px; margin: 40px auto; padding: 0 24px; }}
    .features {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }}
    .card {{ border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; }}
    a.cta {{ display: inline-block; background: white; color: #1d4ed8; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 600; }}
  </style>
</head>
<body>
  <header>
    <h1>{product}</h1>
    <p>The next generation is here.</p>
    <a class="cta" href="#signup">Get early access</a>
  </header>
  <section class="features">
    <div class="card"><h3>Fast</h3><p>Built for speed from the ground up.</p></div>
    <div class="card"><h3>Reliable</h3><p>Designed to last, tested to perform.</p></div>
    <div class="card"><h3>Beautiful</h3><p>Thoughtful design in every detail.</p></div>
  </section>
  <section id="signup"><h2>Be the first to know</h2><p>Sign up for launch updates.</p></section>
  <footer><p style="text-align:center">&copy; 2026 {product}</p></footer>
</body>
</html>
```"""
        return ChatResult(text=text, model="mock-1", input_tokens=len(prompt) // 4, output_tokens=len(text) // 4, latency_ms=5)

    async def generate_image(self, prompt: str, size: str = "1024x1024") -> ImageResult:
        label = _field(prompt, "Product", "Product")[:30]
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#dbeafe"/><stop offset="1" stop-color="#bbf7d0"/></linearGradient></defs>
  <rect width="512" height="512" fill="url(#g)"/>
  <rect x="196" y="120" width="120" height="260" rx="28" fill="#1d4ed8"/>
  <rect x="226" y="90" width="60" height="40" rx="8" fill="#1e3a8a"/>
  <text x="256" y="430" text-anchor="middle" font-family="sans-serif" font-size="26" fill="#1f2937">{label}</text>
  <text x="256" y="465" text-anchor="middle" font-family="sans-serif" font-size="16" fill="#4b5563">mock image (set IMAGE_PROVIDER=openai)</text>
</svg>"""
        return ImageResult(data=svg.encode(), mime_type="image/svg+xml", model="mock-image-1", latency_ms=5)
