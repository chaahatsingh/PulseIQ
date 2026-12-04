from datetime import datetime

import httpx

from app.scrapers.rss import RssScraper, build_post_id, clean_html, normalize_language
from app.scrapers.sources_config import FeedSource

SAMPLE_RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>Example News</title><language>en-US</language>
  <item>
    <title>Markets rally &amp; close higher</title>
    <link>https://example.com/markets</link>
    <guid>12345</guid>
    <description>&lt;p&gt;Stocks rose &lt;b&gt;sharply&lt;/b&gt; today.&lt;/p&gt;</description>
    <pubDate>Mon, 01 Dec 2026 10:30:00 +0200</pubDate>
  </item>
  <item>
    <title>Item without link</title>
  </item>
</channel></rss>"""

FINANCE_FEED = FeedSource("example", "https://example.com/rss", "Markets & Economy", "finance")
BROKEN_FEED = FeedSource("broken", "https://broken.example.com/rss", "Tech News", "technology")


def make_scraper(feeds: list[FeedSource]) -> RssScraper:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "broken.example.com":
            return httpx.Response(503)
        return httpx.Response(200, content=SAMPLE_RSS)

    return RssScraper(feeds=feeds, http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_parses_entries():
    posts = make_scraper([FINANCE_FEED]).fetch()

    assert len(posts) == 1  # the item without a link is skipped
    post = posts[0]
    assert post.source == "rss"
    assert post.source_post_id == "rss:example:12345"
    assert post.text == "Markets rally & close higher\n\nStocks rose sharply today."
    assert post.author == "Example News"  # falls back to feed title
    assert post.language == "en"
    assert post.published_at == datetime(2026, 12, 1, 8, 30)  # converted to UTC
    assert (post.topic_name, post.topic_category) == ("Markets & Economy", "finance")


def test_broken_feed_does_not_stop_others():
    posts = make_scraper([BROKEN_FEED, FINANCE_FEED]).fetch()
    assert [post.source_post_id for post in posts] == ["rss:example:12345"]


def test_long_ids_are_hashed_to_fit_column():
    post_id = build_post_id("feed", "x" * 400)
    assert len(post_id) <= 255
    assert post_id == build_post_id("feed", "x" * 400)  # stable across runs


def test_helpers():
    assert clean_html("<p>Hello&nbsp;<b>world</b></p>") == "Hello world"
    assert normalize_language("en-GB") == "en"
    assert normalize_language(None) == "en"
