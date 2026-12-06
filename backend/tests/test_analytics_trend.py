from datetime import datetime, timedelta

import pytest

from app.models import Content, ContentSentiment, Topic
from app.services.analytics import bucket_start, build_sentiment_trend

NOW = datetime(2026, 12, 5, 14, 30)


def add_post(db, topic, published_at, sentiment=None):
    content = Content(
        source="test", source_post_id=f"post-{db.query(Content).count()}", author="a", text="t",
        url="https://example.com", language="en", published_at=published_at, topic_id=topic.id,
    )
    db.add(content)
    db.flush()
    if sentiment:
        label, score = sentiment
        db.add(ContentSentiment(
            content_id=content.id, label=label, score=score,
            positive=0.3, neutral=0.4, negative=0.3, model_name="m",
        ))


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    """Endpoints use the real clock; pin it so the fixture data lands in known buckets."""
    monkeypatch.setattr("app.services.analytics.utc_now", lambda: NOW)


@pytest.fixture
def topics(db_session):
    tech = Topic(name="AI", category="technology")
    chips = Topic(name="Chips", category="technology")
    finance = Topic(name="Bitcoin", category="finance")
    db_session.add_all([tech, chips, finance])
    db_session.flush()

    add_post(db_session, tech, NOW - timedelta(minutes=10), ("positive", 0.8))   # today
    add_post(db_session, tech, NOW - timedelta(hours=1), ("negative", -0.4))     # today
    add_post(db_session, tech, NOW - timedelta(hours=3))                         # today, unscored
    add_post(db_session, tech, NOW - timedelta(days=2), ("neutral", 0.1))        # 2 days ago
    add_post(db_session, tech, NOW - timedelta(days=30), ("positive", 0.9))      # outside window
    add_post(db_session, tech, NOW + timedelta(days=1), ("positive", 0.9))       # misdated, future
    add_post(db_session, chips, NOW - timedelta(days=2), ("negative", -0.5))
    add_post(db_session, finance, NOW - timedelta(minutes=5), ("negative", -0.9))
    db_session.commit()
    return {"tech": tech, "chips": chips, "finance": finance}


def test_bucket_start():
    assert bucket_start(NOW, "hour") == datetime(2026, 12, 5, 14)
    assert bucket_start(NOW, "day") == datetime(2026, 12, 5)


def test_daily_trend_buckets(db_session, topics):
    trend = build_sentiment_trend(db_session, [topics["tech"].id], "day", 7, "topic", "AI", now=NOW)

    assert len(trend.buckets) == 7
    assert trend.buckets[0].start == datetime(2026, 11, 29)
    today, two_days_ago = trend.buckets[-1], trend.buckets[-3]
    assert (today.total_content, today.scored_content) == (3, 2)
    assert today.average_score == pytest.approx(0.2)
    assert today.counts == {"negative": 1, "neutral": 0, "positive": 1}
    assert two_days_ago.counts["neutral"] == 1
    # Empty buckets are present with no average; old and future posts are excluded.
    assert trend.buckets[1].total_content == 0 and trend.buckets[1].average_score is None
    assert sum(bucket.total_content for bucket in trend.buckets) == 4


def test_hourly_trend_buckets(db_session, topics):
    trend = build_sentiment_trend(db_session, [topics["tech"].id], "hour", 1, "topic", "AI", now=NOW)

    assert len(trend.buckets) == 24
    assert trend.buckets[-1].start == datetime(2026, 12, 5, 14)
    assert trend.buckets[-1].counts["positive"] == 1
    assert trend.buckets[-2].counts["negative"] == 1
    assert trend.buckets[-4].total_content == 1  # unscored post at 11:30


def test_topic_trend_endpoint(client, topics):
    response = client.get(f"/api/v1/analytics/topics/{topics['finance'].id}/trend?interval=day&days=3")
    body = response.json()

    assert response.status_code == 200
    assert (body["scope"], body["name"], body["interval"]) == ("topic", "Bitcoin", "day")
    assert len(body["buckets"]) == 3
    assert body["buckets"][-1]["counts"]["negative"] == 1


def test_category_trend_combines_topics(client, topics):
    body = client.get("/api/v1/analytics/categories/technology/trend?days=7").json()

    assert body["topic_ids"] == sorted([topics["tech"].id, topics["chips"].id])
    two_days_ago = body["buckets"][-3]
    assert two_days_ago["counts"] == {"negative": 1, "neutral": 1, "positive": 0}


@pytest.mark.parametrize(
    ("url", "expected_status"),
    [
        ("/api/v1/analytics/topics/999/trend", 404),
        ("/api/v1/analytics/categories/nope/trend", 404),
        ("/api/v1/analytics/categories/technology/trend?interval=week", 422),
        ("/api/v1/analytics/categories/technology/trend?days=0", 422),
        ("/api/v1/analytics/categories/technology/trend?days=91", 422),
        ("/api/v1/analytics/categories/technology/trend?interval=hour&days=15", 422),
    ],
)
def test_trend_validation(client, topics, url, expected_status):
    assert client.get(url).status_code == expected_status
