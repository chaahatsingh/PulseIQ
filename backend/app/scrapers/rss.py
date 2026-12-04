import hashlib
import html
import logging
import re
from datetime import datetime, timezone

import feedparser
import httpx

from app.scrapers.base import BaseScraper, ScrapedPost
from app.scrapers.sources_config import RSS_FEEDS, RSS_MAX_ENTRIES_PER_FEED, FeedSource

logger = logging.getLogger(__name__)

# Generic client name; some sites reject requests with no User-Agent.
USER_AGENT = "PulseIQ/0.2 (news aggregator)"

# Limits from the Content model's columns.
MAX_POST_ID_LENGTH = 255
MAX_URL_LENGTH = 500

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
WHITESPACE_PATTERN = re.compile(r"\s+")


class RssScraper(BaseScraper):
    source_name = "rss"

    def __init__(self, feeds: list[FeedSource] = RSS_FEEDS, http_client: httpx.Client | None = None):
        self.feeds = feeds
        # We download with httpx (not feedparser's built-in fetcher) to get timeouts
        # and so tests can swap in a fake transport.
        self.http_client = http_client or httpx.Client(
            timeout=20, follow_redirects=True, headers={"User-Agent": USER_AGENT}
        )

    def fetch(self) -> list[ScrapedPost]:
        posts: list[ScrapedPost] = []
        for feed in self.feeds:
            # One broken feed shouldn't stop the rest.
            try:
                response = self.http_client.get(feed.url)
                response.raise_for_status()
            except httpx.HTTPError as error:
                logger.warning("RSS feed %s failed: %s", feed.key, error)
                continue

            parsed_feed = feedparser.parse(response.content)
            feed_language = normalize_language(parsed_feed.feed.get("language"))
            feed_title = parsed_feed.feed.get("title") or feed.key

            for entry in parsed_feed.entries[:RSS_MAX_ENTRIES_PER_FEED]:
                post = self._parse_entry(entry, feed, feed_language, feed_title)
                if post is not None:
                    posts.append(post)
        return posts

    def _parse_entry(self, entry, feed: FeedSource, language: str, feed_title: str) -> ScrapedPost | None:
        link = entry.get("link", "")
        if not link or len(link) > MAX_URL_LENGTH:
            return None

        title = clean_html(entry.get("title", ""))
        summary = clean_html(entry.get("summary", ""))
        # Sentiment needs the headline and the summary, so store both.
        text = f"{title}\n\n{summary}".strip() if summary and summary != title else title
        if not text:
            return None

        return ScrapedPost(
            source=self.source_name,
            source_post_id=build_post_id(feed.key, entry.get("id") or link),
            author=entry.get("author") or feed_title,
            text=text,
            url=link,
            language=language,
            published_at=entry_timestamp(entry),
            topic_name=feed.topic,
            topic_category=feed.category,
        )


def build_post_id(feed_key: str, entry_id: str) -> str:
    # Prefix with the feed key: some outlets use short numeric IDs that could collide.
    post_id = f"rss:{feed_key}:{entry_id}"
    if len(post_id) > MAX_POST_ID_LENGTH:
        # Too long for the column: a hash is still unique and stable across runs.
        post_id = f"rss:{feed_key}:sha256:{hashlib.sha256(entry_id.encode()).hexdigest()}"
    return post_id


def clean_html(raw_text: str) -> str:
    """Strip tags and decode entities from feed summaries.

    A regex is enough here: we only need readable text, not a faithful HTML parse.
    """
    without_tags = HTML_TAG_PATTERN.sub(" ", raw_text)
    return WHITESPACE_PATTERN.sub(" ", html.unescape(without_tags)).strip()


def normalize_language(language: str | None) -> str:
    """'en-US' / 'en-gb' -> 'en', so it matches Bluesky's codes and is easy to filter."""
    if not language:
        return "en"
    return language.split("-")[0].lower()


def entry_timestamp(entry) -> datetime:
    """feedparser gives published/updated times as UTC struct_time; fall back to now."""
    time_struct = entry.get("published_parsed") or entry.get("updated_parsed")
    if time_struct:
        return datetime(*time_struct[:6])
    return datetime.now(timezone.utc).replace(tzinfo=None)
