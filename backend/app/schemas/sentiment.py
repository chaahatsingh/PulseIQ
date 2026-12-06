from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

SentimentLabel = Literal["negative", "neutral", "positive"]
SENTIMENT_LABELS: tuple[SentimentLabel, ...] = ("negative", "neutral", "positive")


class SentimentResponse(BaseModel):
    label: SentimentLabel
    score: float
    positive: float
    neutral: float
    negative: float
    model_name: str
    analyzed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopicSentimentSummary(BaseModel):
    topic_id: int
    topic_name: str
    total_content: int
    scored_content: int  # less than total while the worker hasn't scored new posts yet
    counts: dict[SentimentLabel, int]
    percentages: dict[SentimentLabel, float]  # share of scored content, 0-100
    average_score: float | None  # None when nothing is scored yet
