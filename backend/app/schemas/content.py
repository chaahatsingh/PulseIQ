from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.sentiment import SentimentResponse


class ContentCreate(BaseModel):
    source: str
    source_post_id: str
    author: str
    text: str
    url: str
    language: str
    published_at: datetime
    topic_id: int | None = None


class ContentResponse(BaseModel):
    id: int
    source: str
    source_post_id: str
    author: str
    text: str
    url: str
    language: str
    published_at: datetime
    scraped_at: datetime
    topic_id: int | None
    sentiment: SentimentResponse | None = None  # None until the worker scores it

    model_config = ConfigDict(from_attributes=True)
