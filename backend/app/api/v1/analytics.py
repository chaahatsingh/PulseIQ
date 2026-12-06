from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.topics import get_topic_or_404
from app.crud.topic import get_all_topics
from app.db.dependencies import get_db
from app.schemas.analytics import SentimentTrend, TrendInterval, TrendingResponse
from app.services.analytics import build_sentiment_trend, find_trending_topics

router = APIRouter(prefix="/analytics", tags=["analytics"])

MAX_DAYS = 90
# Hourly buckets get unreadable (and the response large) past two weeks.
MAX_DAYS_HOURLY = 14


def validate_window(interval: TrendInterval, days: int) -> None:
    if interval == "hour" and days > MAX_DAYS_HOURLY:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"interval=hour supports at most days={MAX_DAYS_HOURLY}",
        )


@router.get("/topics/{topic_id}/trend", response_model=SentimentTrend)
def topic_trend_endpoint(
    topic_id: int,
    interval: TrendInterval = Query("day"),
    days: int = Query(7, ge=1, le=MAX_DAYS),
    db: Session = Depends(get_db),
):
    validate_window(interval, days)
    topic = get_topic_or_404(db, topic_id)
    return build_sentiment_trend(db, [topic.id], interval, days, scope="topic", name=topic.name)


@router.get("/categories/{category}/trend", response_model=SentimentTrend)
def category_trend_endpoint(
    category: str,
    interval: TrendInterval = Query("day"),
    days: int = Query(7, ge=1, le=MAX_DAYS),
    db: Session = Depends(get_db),
):
    validate_window(interval, days)
    topics = get_all_topics(db, category=category)
    if not topics:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No topics in this category")
    topic_ids = sorted(topic.id for topic in topics)
    return build_sentiment_trend(db, topic_ids, interval, days, scope="category", name=category)


@router.get("/trending", response_model=TrendingResponse)
def trending_topics_endpoint(
    hours: int = Query(24, ge=1, le=72, description="Length of the 'recent' window"),
    limit: int = Query(10, ge=1, le=50),
    min_posts: int = Query(5, ge=1, description="Ignore topics with fewer recent posts"),
    category: str | None = None,
    db: Session = Depends(get_db),
):
    return find_trending_topics(db, hours=hours, limit=limit, min_posts=min_posts, category=category)
