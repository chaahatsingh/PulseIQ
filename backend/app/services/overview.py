"""Aggregates behind the module and dashboard endpoints.

One grouped query counts posts per (topic, sentiment label) for the window; everything else
(per-topic, per-category, global) is summed from that in Python.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Content, ContentSentiment, Topic
from app.models.content import utc_now
from app.schemas.overview import (
    CategoryOverview,
    DashboardResponse,
    ModuleOverview,
    SentimentOverview,
    TopicOverview,
)
from app.schemas.sentiment import SENTIMENT_LABELS
from app.services.analytics import build_sentiment_trend, find_trending_topics

NOTABLE_POSTS_PER_MODULE = 5
DASHBOARD_TRENDING_LIMIT = 5


@dataclass
class _Stats:
    unscored: int = 0
    score_sum: float = 0.0
    counts: dict[str, int] = field(default_factory=lambda: {label: 0 for label in SENTIMENT_LABELS})

    def add(self, other: "_Stats") -> None:
        self.unscored += other.unscored
        self.score_sum += other.score_sum
        for label, count in other.counts.items():
            self.counts[label] += count

    def to_overview(self) -> SentimentOverview:
        scored = sum(self.counts.values())
        return SentimentOverview(
            total_content=scored + self.unscored,
            scored_content=scored,
            counts=self.counts,
            percentages={
                label: round(100 * count / scored, 1) if scored else 0.0 for label, count in self.counts.items()
            },
            average_score=round(self.score_sum / scored, 4) if scored else None,
        )


def _stats_per_topic(db: Session, topic_ids: list[int], since: datetime, now: datetime) -> dict[int, _Stats]:
    rows = db.execute(
        select(Content.topic_id, ContentSentiment.label, func.count(), func.sum(ContentSentiment.score))
        .outerjoin(ContentSentiment)
        .where(Content.topic_id.in_(topic_ids), Content.published_at >= since, Content.published_at <= now)
        .group_by(Content.topic_id, ContentSentiment.label)
    )
    stats: dict[int, _Stats] = defaultdict(_Stats)
    for topic_id, label, count, score_sum in rows:
        if label is None:
            stats[topic_id].unscored += count
        else:
            stats[topic_id].counts[label] += count
            stats[topic_id].score_sum += score_sum or 0.0
    return stats


def _combine(stats_list) -> _Stats:
    combined = _Stats()
    for stats in stats_list:
        combined.add(stats)
    return combined


def _notable_posts(db: Session, topic_ids: list[int], since: datetime, now: datetime, positive: bool) -> list[Content]:
    score = ContentSentiment.score
    return list(
        db.scalars(
            select(Content)
            .join(ContentSentiment)
            .where(
                Content.topic_id.in_(topic_ids),
                Content.published_at >= since,
                Content.published_at <= now,
                score > 0 if positive else score < 0,  # a "most positive" list shouldn't contain negatives
            )
            .options(selectinload(Content.sentiment))
            .order_by(score.desc() if positive else score.asc(), Content.id)
            .limit(NOTABLE_POSTS_PER_MODULE)
        )
    )


def build_module_overview(db: Session, category: str, topics: list[Topic], days: int) -> ModuleOverview:
    now = utc_now()
    since = now - timedelta(days=days)
    topic_ids = sorted(topic.id for topic in topics)
    per_topic = _stats_per_topic(db, topic_ids, since, now)

    topic_overviews = [
        TopicOverview(topic_id=topic.id, topic_name=topic.name, sentiment=per_topic[topic.id].to_overview())
        for topic in topics
    ]
    topic_overviews.sort(key=lambda item: item.sentiment.total_content, reverse=True)

    return ModuleOverview(
        category=category,
        days=days,
        sentiment=_combine(per_topic.values()).to_overview(),
        daily_trend=build_sentiment_trend(db, topic_ids, "day", days, scope="category", name=category, now=now),
        topics=topic_overviews,
        most_positive=_notable_posts(db, topic_ids, since, now, positive=True),
        most_negative=_notable_posts(db, topic_ids, since, now, positive=False),
    )


def build_dashboard(db: Session, days: int) -> DashboardResponse:
    now = utc_now()
    topics = list(db.scalars(select(Topic)))
    per_topic = _stats_per_topic(db, [topic.id for topic in topics], now - timedelta(days=days), now)

    topics_by_category: dict[str, list[Topic]] = defaultdict(list)
    for topic in topics:
        topics_by_category[topic.category].append(topic)

    categories = [
        CategoryOverview(
            category=category,
            topic_count=len(category_topics),
            sentiment=_combine(per_topic[topic.id] for topic in category_topics).to_overview(),
        )
        for category, category_topics in topics_by_category.items()
    ]
    categories.sort(key=lambda item: item.sentiment.total_content, reverse=True)

    return DashboardResponse(
        days=days,
        generated_at=now,
        sentiment=_combine(per_topic[topic.id] for topic in topics).to_overview(),
        categories=categories,
        trending=find_trending_topics(db, hours=24, limit=DASHBOARD_TRENDING_LIMIT, min_posts=5, now=now),
    )
