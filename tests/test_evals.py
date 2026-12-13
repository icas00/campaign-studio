from app.evals import check_landing_page, check_social_post, score
from app.schemas import SocialPost
from app.services import extract_html, extract_json


def by_name(checks):
    return {c.name: c.passed for c in checks}


def test_good_tweet_passes_all_checks():
    post = SocialPost(platform="twitter", text="Meet MobiZ10. Pre-order today!", hashtags=["#MobiZ10", "#Launch"])
    checks = check_social_post(post, "MobiZ10")
    assert score(checks) == 1.0


def test_tweet_over_280_chars_fails_length():
    post = SocialPost(platform="twitter", text="MobiZ10 " + "x" * 300, hashtags=["#A"])
    assert by_name(check_social_post(post, "MobiZ10"))["length"] is False


def test_missing_product_and_cta_are_flagged():
    post = SocialPost(platform="instagram", text="A great phone is coming.", hashtags=["#a", "#b", "#c"])
    result = by_name(check_social_post(post, "MobiZ10"))
    assert result["mentions_product"] is False
    assert result["call_to_action"] is False


def test_bad_hashtag_format_is_flagged():
    post = SocialPost(platform="twitter", text="MobiZ10 is here, shop now", hashtags=["#ok", "not ok"])
    assert by_name(check_social_post(post, "MobiZ10"))["hashtag_format"] is False


def test_landing_page_checks():
    html = """<!DOCTYPE html><html><head><meta name="viewport" content="x"><title>T</title>
    <style>body{}</style></head><body><h1>MobiZ10</h1></body></html>"""
    assert score(check_landing_page(html, "MobiZ10")) == 1.0


def test_landing_page_external_script_and_two_h1_fail():
    html = """<!DOCTYPE html><html><head><title>T</title><script src="https://cdn.x/y.js"></script></head>
    <body><h1>A</h1><h1>B</h1></body></html>"""
    result = by_name(check_landing_page(html, "MobiZ10"))
    assert result["self_contained"] is False
    assert result["single_h1"] is False
    assert result["mobile_viewport"] is False


def test_extract_json_handles_fences_and_chatter():
    text = 'Sure! Here you go:\n```json\n{"posts": []}\n```\nHope that helps.'
    assert extract_json(text) == {"posts": []}


def test_extract_html_from_code_block():
    assert extract_html("Here:\n```html\n<p>hi</p>\n```") == "<p>hi</p>"
