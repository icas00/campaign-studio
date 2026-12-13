"""Automatic quality checks on model output (LLM output is never trusted blindly).

Each check is a small, deterministic, testable function. The score is the share
of checks that passed, shown in the UI so users can see output quality at a glance.
"""

import re
from html.parser import HTMLParser

from app.schemas import EvalCheck, SocialPost

PLATFORM_LIMITS = {"twitter": 280, "instagram": 2200, "linkedin": 3000}
HASHTAG_RANGE = {"twitter": (1, 3), "instagram": (3, 10), "linkedin": (1, 5)}
CTA_PATTERNS = [
    r"\bpre-?order\b", r"\bshop\b", r"\bbuy\b", r"\border\b", r"\bsign up\b", r"\bjoin\b",
    r"\blearn more\b", r"\btry\b", r"\bvisit\b", r"\blink in bio\b", r"\bdiscover\b",
    r"\bget (yours|started|early access)\b", r"\bregister\b", r"\bsubscribe\b", r"\bfind out\b",
    r"\bcheck (it )?out\b", r"\bdon'?t miss\b", r"\bbe (the )?first\b",
]


def score(checks: list[EvalCheck]) -> float:
    return round(sum(c.passed for c in checks) / len(checks), 2) if checks else 0.0


def check_social_post(post: SocialPost, product_name: str) -> list[EvalCheck]:
    full = f"{post.text} {' '.join(post.hashtags)}".strip()
    limit = PLATFORM_LIMITS[post.platform]
    lo, hi = HASHTAG_RANGE[post.platform]
    n_tags = len(post.hashtags)
    has_cta = any(re.search(p, post.text, re.IGNORECASE) for p in CTA_PATTERNS)
    bad_tags = [t for t in post.hashtags if not re.fullmatch(r"#\w+", t)]

    return [
        EvalCheck(name="length", passed=len(full) <= limit, detail=f"{len(full)}/{limit} chars"),
        EvalCheck(
            name="mentions_product",
            passed=product_name.lower() in post.text.lower(),
            detail=f"'{product_name}' {'found' if product_name.lower() in post.text.lower() else 'missing'}",
        ),
        EvalCheck(name="hashtag_count", passed=lo <= n_tags <= hi, detail=f"{n_tags} (expected {lo}-{hi})"),
        EvalCheck(
            name="hashtag_format",
            passed=not bad_tags,
            detail="ok" if not bad_tags else f"invalid: {', '.join(bad_tags)}",
        ),
        EvalCheck(name="call_to_action", passed=has_cta, detail="found" if has_cta else "no CTA detected"),
    ]


class _PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags: dict[str, int] = {}
        self.h1_text = ""
        self._in_h1 = False
        self.has_viewport = False
        self.external_refs: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags[tag] = self.tags.get(tag, 0) + 1
        if tag == "h1":
            self._in_h1 = True
        if tag == "meta" and a.get("name") == "viewport":
            self.has_viewport = True
        for attr in ("src", "href"):
            val = a.get(attr) or ""
            if tag in ("script", "link", "img") and val.startswith(("http://", "https://", "//")):
                self.external_refs.append(val)

    def handle_endtag(self, tag):
        if tag == "h1":
            self._in_h1 = False

    def handle_data(self, data):
        if self._in_h1:
            self.h1_text += data


def check_landing_page(html: str, product_name: str) -> list[EvalCheck]:
    p = _PageInspector()
    p.feed(html)
    h1_count = p.tags.get("h1", 0)
    return [
        EvalCheck(name="has_doctype", passed=html.lstrip().lower().startswith("<!doctype html"), detail=""),
        EvalCheck(name="has_title", passed=p.tags.get("title", 0) == 1, detail=""),
        EvalCheck(name="single_h1", passed=h1_count == 1, detail=f"{h1_count} <h1> found"),
        EvalCheck(
            name="h1_has_product",
            passed=product_name.lower() in p.h1_text.lower(),
            detail=p.h1_text.strip()[:60],
        ),
        EvalCheck(name="mobile_viewport", passed=p.has_viewport, detail=""),
        EvalCheck(name="embedded_css", passed=p.tags.get("style", 0) >= 1, detail=""),
        EvalCheck(
            name="self_contained",
            passed=not p.external_refs,
            detail="ok" if not p.external_refs else f"external: {p.external_refs[:3]}",
        ),
    ]
