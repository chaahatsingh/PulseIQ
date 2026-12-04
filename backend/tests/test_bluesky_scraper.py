from datetime import datetime

import httpx
import pytest

from app.scrapers.bluesky import BlueskyAuthError, BlueskyScraper, parse_timestamp
from app.scrapers.sources_config import SearchQuery

SEARCHES = [
    SearchQuery("stock market", "Stock Market", "finance"),
    SearchQuery("ransomware", "Ransomware", "cybersecurity"),
]


def fake_post(post_key: str, text: str = "Markets are up today") -> dict:
    return {
        "uri": f"at://did:plc:abc123/app.bsky.feed.post/{post_key}",
        "author": {"handle": "trader.bsky.social"},
        "record": {"text": text, "createdAt": "2026-12-01T10:30:00.000Z", "langs": ["en"]},
        "indexedAt": "2026-12-01T10:30:05.000Z",
    }


def make_scraper(search_handler) -> BlueskyScraper:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("createSession"):
            return httpx.Response(200, json={"accessJwt": "fake-token"})
        assert request.headers["Authorization"] == "Bearer fake-token"
        return search_handler(request)

    return BlueskyScraper(
        searches=SEARCHES,
        handle="me.bsky.social",
        app_password="app-pass",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_fetch_parses_posts_and_tags_topics():
    def search_handler(request):
        key = "p1" if request.url.params["q"] == "stock market" else "p2"
        return httpx.Response(200, json={"posts": [fake_post(key)]})

    posts = make_scraper(search_handler).fetch()

    assert [(post.topic_name, post.topic_category) for post in posts] == [
        ("Stock Market", "finance"),
        ("Ransomware", "cybersecurity"),
    ]
    first = posts[0]
    assert first.source == "bluesky"
    assert first.source_post_id == "at://did:plc:abc123/app.bsky.feed.post/p1"
    assert first.url == "https://bsky.app/profile/trader.bsky.social/post/p1"
    assert first.language == "en"
    assert first.published_at == datetime(2026, 12, 1, 10, 30)


def test_skips_posts_without_text():
    def search_handler(request):
        return httpx.Response(200, json={"posts": [fake_post("p1", text="   ")]})

    assert make_scraper(search_handler).fetch() == []


def test_one_failed_search_does_not_stop_others():
    def search_handler(request):
        if request.url.params["q"] == "stock market":
            return httpx.Response(500)
        return httpx.Response(200, json={"posts": [fake_post("p2")]})

    posts = make_scraper(search_handler).fetch()
    assert [post.topic_name for post in posts] == ["Ransomware"]


def test_missing_credentials_raise_clear_error():
    scraper = BlueskyScraper(searches=SEARCHES, http_client=httpx.Client())
    scraper.handle = scraper.app_password = None
    with pytest.raises(BlueskyAuthError, match="BLUESKY_HANDLE"):
        scraper.fetch()


def test_wrong_password_raises_auth_error():
    transport = httpx.MockTransport(lambda request: httpx.Response(401))
    scraper = BlueskyScraper(
        searches=SEARCHES, handle="me", app_password="wrong", http_client=httpx.Client(transport=transport)
    )
    with pytest.raises(BlueskyAuthError, match="login failed"):
        scraper.fetch()


def test_parse_timestamp_handles_offsets_and_bad_values():
    assert parse_timestamp("2026-12-01T12:30:00+02:00") == datetime(2026, 12, 1, 10, 30)
    assert isinstance(parse_timestamp(None), datetime)
    assert isinstance(parse_timestamp("not a date"), datetime)
