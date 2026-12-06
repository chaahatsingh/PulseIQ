from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.sentiment import SentimentLabel

TrendInterval = Literal["hour", "day"]


class TrendBucket(BaseModel):
    start: datetime  # UTC; the bucket covers [start, start + interval)
    total_content: int
    scored_content: int
    average_score: float | None  # None when nothing in the bucket is scored
    counts: dict[SentimentLabel, int]


class SentimentTrend(BaseModel):
    scope: Literal["topic", "category"]
    name: str  # topic name or category
    topic_ids: list[int]
    interval: TrendInterval
    start: datetime
    end: datetime
    buckets: list[TrendBucket]  # oldest first, empty buckets included so charts have no gaps


class TrendingTopic(BaseModel):
    topic_id: int
    topic_name: str
    category: str
    recent_count: int  # posts published in the window
    baseline_average_count: float | None  # average posts per window-length period before it
    spike_ratio: float | None  # (recent + 1) / (baseline + 1); None without a baseline
    recent_average_score: float | None
    baseline_average_score: float | None
    sentiment_shift: float | None  # recent minus baseline average score


class TrendingResponse(BaseModel):
    hours: int
    generated_at: datetime
    baseline_windows_used: int  # 0 means we haven't collected long enough for a baseline
    topics: list[TrendingTopic]  # ranked by spike_ratio, or by volume when there's no baseline
