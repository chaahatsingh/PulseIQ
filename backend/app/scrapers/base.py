from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel


class ScrapedPost(BaseModel):
    """One item fetched from an external source, before it is saved.

    Scrapers only describe the topic by name/category; the ingestion service
    turns that into a real Topic row, so scrapers never touch the database.
    """

    source: str
    source_post_id: str
    author: str
    text: str
    url: str
    language: str
    published_at: datetime
    topic_name: str | None = None
    topic_category: str | None = None


class BaseScraper(ABC):
    # Short identifier stored in Content.source, e.g. "bluesky" or "rss".
    source_name: str

    @abstractmethod
    def fetch(self) -> list[ScrapedPost]:
        """Fetch the latest posts from the source."""
