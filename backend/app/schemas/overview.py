from datetime import datetime

from pydantic import BaseModel

from app.schemas.analytics import SentimentTrend, TrendingResponse
from app.schemas.content import ContentResponse
from app.schemas.sentiment import SentimentLabel


class SentimentOverview(BaseModel):
    total_content: int
    scored_content: int
    counts: dict[SentimentLabel, int]
    percentages: dict[SentimentLabel, float]  # share of scored content, 0-100
    average_score: float | None


class TopicOverview(BaseModel):
    topic_id: int
    topic_name: str
    sentiment: SentimentOverview


class ModuleOverview(BaseModel):
    category: str
    days: int
    sentiment: SentimentOverview
    daily_trend: SentimentTrend
    topics: list[TopicOverview]  # busiest first
    most_positive: list[ContentResponse]
    most_negative: list[ContentResponse]


class CategoryOverview(BaseModel):
    category: str
    topic_count: int
    sentiment: SentimentOverview


class DashboardResponse(BaseModel):
    days: int
    generated_at: datetime
    sentiment: SentimentOverview
    categories: list[CategoryOverview]  # busiest first
    trending: TrendingResponse  # last 24 hours
