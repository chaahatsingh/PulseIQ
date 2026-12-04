import logging
from datetime import datetime, timezone

import httpx

from app.config import settings
from app.scrapers.base import BaseScraper, ScrapedPost
from app.scrapers.sources_config import (
    BLUESKY_LANGUAGE,
    BLUESKY_POSTS_PER_SEARCH,
    BLUESKY_SEARCHES,
    SearchQuery,
)

logger = logging.getLogger(__name__)

BLUESKY_API_BASE = "https://bsky.social/xrpc"


class BlueskyAuthError(RuntimeError):
    pass


class BlueskyScraper(BaseScraper):
    source_name = "bluesky"

    def __init__(
        self,
        searches: list[SearchQuery] = BLUESKY_SEARCHES,
        handle: str | None = None,
        app_password: str | None = None,
        http_client: httpx.Client | None = None,
    ):
        self.searches = searches
        self.handle = handle or settings.bluesky_handle
        self.app_password = app_password or settings.bluesky_app_password
        # Tests pass a client with a fake transport, so no real network calls happen.
        self.http_client = http_client or httpx.Client(timeout=20)

    def fetch(self) -> list[ScrapedPost]:
        access_token = self._login()
        posts: list[ScrapedPost] = []

        for search in self.searches:
            # One failing search (timeout, rate limit) shouldn't throw away the others.
            try:
                raw_posts = self._search(access_token, search.query)
            except httpx.HTTPError as error:
                logger.warning("Bluesky search %r failed: %s", search.query, error)
                continue

            for raw_post in raw_posts:
                parsed = self._parse_post(raw_post, search)
                if parsed is not None:
                    posts.append(parsed)

        return posts

    def _login(self) -> str:
        if not self.handle or not self.app_password:
            raise BlueskyAuthError("Set BLUESKY_HANDLE and BLUESKY_APP_PASSWORD in .env")

        response = self.http_client.post(
            f"{BLUESKY_API_BASE}/com.atproto.server.createSession",
            json={"identifier": self.handle, "password": self.app_password},
        )
        if response.status_code == 401:
            raise BlueskyAuthError("Bluesky login failed: check handle and app password")
        response.raise_for_status()
        return response.json()["accessJwt"]

    def _search(self, access_token: str, query: str) -> list[dict]:
        response = self.http_client.get(
            f"{BLUESKY_API_BASE}/app.bsky.feed.searchPosts",
            params={
                "q": query,
                "sort": "latest",
                "lang": BLUESKY_LANGUAGE,
                "limit": BLUESKY_POSTS_PER_SEARCH,
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json().get("posts", [])

    def _parse_post(self, raw_post: dict, search: SearchQuery) -> ScrapedPost | None:
        record = raw_post.get("record", {})
        text = record.get("text", "").strip()
        if not text:
            return None  # image-only posts have nothing to analyse

        author = raw_post.get("author", {})
        handle = author.get("handle", "unknown")
        post_uri = raw_post["uri"]  # e.g. at://did:plc:abc/app.bsky.feed.post/3kxyz
        post_key = post_uri.rsplit("/", 1)[-1]
        languages = record.get("langs") or ["unknown"]

        return ScrapedPost(
            source=self.source_name,
            source_post_id=post_uri,
            author=handle,
            text=text,
            url=f"https://bsky.app/profile/{handle}/post/{post_key}",
            language=languages[0],
            published_at=parse_timestamp(record.get("createdAt") or raw_post.get("indexedAt")),
            topic_name=search.topic,
            topic_category=search.category,
        )


def parse_timestamp(value: str | None) -> datetime:
    """Convert a Bluesky ISO timestamp to naive UTC (our DB columns are timezone-less).

    createdAt is set by the posting app and is occasionally missing or malformed,
    so fall back to the current time rather than dropping the post.
    """
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed
