"""Sentiment trends: post volume and sentiment per time bucket.

Bucketing happens in Python rather than SQL because date_trunc is Postgres-only (tests run on
SQLite). At our volume (~1k posts/day) that's cheap; a pre-aggregated daily table can replace it later.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Content, ContentSentiment, Topic
from app.models.content import utc_now
from app.schemas.analytics import SentimentTrend, TrendBucket, TrendInterval, TrendingResponse, TrendingTopic
from app.schemas.sentiment import SENTIMENT_LABELS

INTERVAL_LENGTHS: dict[TrendInterval, timedelta] = {"hour": timedelta(hours=1), "day": timedelta(days=1)}


def bucket_start(timestamp: datetime, interval: TrendInterval) -> datetime:
    truncated = timestamp.replace(minute=0, second=0, microsecond=0)
    return truncated.replace(hour=0) if interval == "day" else truncated


@dataclass
class _BucketTotals:
    total_content: int = 0
    score_sum: float = 0.0
    counts: dict[str, int] = field(default_factory=lambda: {label: 0 for label in SENTIMENT_LABELS})

    def to_bucket(self, start: datetime) -> TrendBucket:
        scored = sum(self.counts.values())
        return TrendBucket(
            start=start,
            total_content=self.total_content,
            scored_content=scored,
            average_score=round(self.score_sum / scored, 4) if scored else None,
            counts=self.counts,
        )


def build_sentiment_trend(
    db: Session,
    topic_ids: list[int],
    interval: TrendInterval,
    days: int,
    scope: str,
    name: str,
    now: datetime | None = None,
) -> SentimentTrend:
    now = now or utc_now()
    step = INTERVAL_LENGTHS[interval]
    bucket_count = days if interval == "day" else days * 24
    # The last bucket is the current (partial) hour/day.
    window_start = bucket_start(now, interval) - step * (bucket_count - 1)

    # Upper bound drops posts with future timestamps (some feeds misdate items).
    rows = db.execute(
        select(Content.published_at, ContentSentiment.label, ContentSentiment.score)
        .outerjoin(ContentSentiment)
        .where(
            Content.topic_id.in_(topic_ids),
            Content.published_at >= window_start,
            Content.published_at <= now,
        )
    )

    starts = [window_start + step * index for index in range(bucket_count)]
    totals = {start: _BucketTotals() for start in starts}
    for published_at, label, score in rows:
        bucket = totals[bucket_start(published_at, interval)]
        bucket.total_content += 1
        if label is not None:
            bucket.counts[label] += 1
            bucket.score_sum += score

    return SentimentTrend(
        scope=scope,
        name=name,
        topic_ids=topic_ids,
        interval=interval,
        start=window_start,
        end=now,
        buckets=[totals[start].to_bucket(start) for start in starts],
    )


MAX_BASELINE_WINDOWS = 7


@dataclass
class _PeriodStats:
    count: int = 0
    scored: int = 0
    score_sum: float = 0.0

    def average_score(self) -> float | None:
        return round(self.score_sum / self.scored, 4) if self.scored else None


def _baseline_windows_available(db: Session, window_start: datetime, window: timedelta) -> int:
    """How many full windows before `window_start` we were actually collecting data for.

    Counting windows before the first scrape would dilute every topic's baseline with empty
    periods and make everything look like a spike.
    """
    # Topic posts only: manually created rows without a topic (e.g. API test posts) predate real collection.
    first_collected = db.scalar(select(func.min(Content.scraped_at)).where(Content.topic_id.is_not(None)))
    if first_collected is None or first_collected >= window_start:
        return 0
    return min(MAX_BASELINE_WINDOWS, int((window_start - first_collected) / window))


def find_trending_topics(
    db: Session,
    hours: int,
    limit: int,
    min_posts: int,
    category: str | None = None,
    now: datetime | None = None,
) -> TrendingResponse:
    now = now or utc_now()
    window = timedelta(hours=hours)
    window_start = now - window
    baseline_windows = _baseline_windows_available(db, window_start, window)
    baseline_start = window_start - window * baseline_windows

    query = (
        select(Content.topic_id, Content.published_at, ContentSentiment.score)
        .outerjoin(ContentSentiment)
        .where(Content.topic_id.is_not(None), Content.published_at >= baseline_start, Content.published_at <= now)
    )
    recent: dict[int, _PeriodStats] = {}
    baseline: dict[int, _PeriodStats] = {}
    for topic_id, published_at, score in db.execute(query):
        stats = (recent if published_at >= window_start else baseline).setdefault(topic_id, _PeriodStats())
        stats.count += 1
        if score is not None:
            stats.scored += 1
            stats.score_sum += score

    topic_query = select(Topic).where(Topic.id.in_(recent))
    if category:
        topic_query = topic_query.where(Topic.category == category)

    trending = []
    for topic in db.scalars(topic_query):
        current = recent[topic.id]
        if current.count < min_posts:
            continue  # too few posts to call it a trend
        before = baseline.get(topic.id, _PeriodStats())
        recent_score, baseline_score = current.average_score(), before.average_score()

        baseline_average = before.count / baseline_windows if baseline_windows else None
        # +1 on both sides keeps tiny baselines (0 or 1 posts) from producing absurd ratios.
        spike_ratio = (current.count + 1) / (baseline_average + 1) if baseline_average is not None else None
        shift = recent_score - baseline_score if recent_score is not None and baseline_score is not None else None
        trending.append(TrendingTopic(
            topic_id=topic.id,
            topic_name=topic.name,
            category=topic.category,
            recent_count=current.count,
            baseline_average_count=round(baseline_average, 2) if baseline_average is not None else None,
            spike_ratio=round(spike_ratio, 2) if spike_ratio is not None else None,
            recent_average_score=recent_score,
            baseline_average_score=baseline_score,
            sentiment_shift=round(shift, 4) if shift is not None else None,
        ))

    trending.sort(key=lambda item: (item.spike_ratio or 0, item.recent_count), reverse=True)
    if not baseline_windows:
        trending.sort(key=lambda item: item.recent_count, reverse=True)
    return TrendingResponse(
        hours=hours, generated_at=now, baseline_windows_used=baseline_windows, topics=trending[:limit]
    )
