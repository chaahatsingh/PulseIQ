from datetime import datetime, timedelta

import pytest

from app.models import Content, ContentSentiment, Topic
from app.services.analytics import find_trending_topics

NOW = datetime(2026, 12, 10, 12, 0)


def add_posts(db, topic, count, hours_ago, score=None):
    for _ in range(count):
        content = Content(
            source="test", source_post_id=f"post-{db.query(Content).count()}", author="a", text="t",
            url="https://example.com", language="en", topic_id=topic.id,
            published_at=NOW - timedelta(hours=hours_ago), scraped_at=NOW - timedelta(days=5),
        )
        db.add(content)
        db.flush()
        if score is not None:
            db.add(ContentSentiment(
                content_id=content.id, label="neutral", score=score,
                positive=0.3, neutral=0.4, negative=0.3, model_name="m",
            ))


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr("app.services.analytics.utc_now", lambda: NOW)


@pytest.fixture
def topics(db_session):
    spiking = Topic(name="Spiking", category="tech")
    steady = Topic(name="Steady", category="tech")
    quiet = Topic(name="Quiet", category="finance")
    db_session.add_all([spiking, steady, quiet])
    db_session.flush()
    # Tracking started 5 days ago -> 4 full 24h baseline windows before the recent one.
    add_posts(db_session, spiking, 20, hours_ago=2, score=-0.6)
    add_posts(db_session, spiking, 4, hours_ago=48, score=0.4)    # baseline: 1/window
    add_posts(db_session, steady, 8, hours_ago=2, score=0.2)
    add_posts(db_session, steady, 32, hours_ago=60, score=0.2)    # baseline: 8/window
    add_posts(db_session, quiet, 2, hours_ago=1)                  # below min_posts
    db_session.commit()
    return spiking, steady, quiet


def test_spiking_topic_ranks_first_with_sentiment_shift(db_session, topics):
    result = find_trending_topics(db_session, hours=24, limit=10, min_posts=5)

    assert result.baseline_windows_used == 4
    assert [item.topic_name for item in result.topics] == ["Spiking", "Steady"]  # Quiet filtered out
    spiking = result.topics[0]
    assert spiking.recent_count == 20
    assert spiking.baseline_average_count == 1.0
    assert spiking.spike_ratio == pytest.approx(10.5)  # 21 / 2
    assert spiking.sentiment_shift == pytest.approx(-1.0)  # -0.6 vs +0.4
    assert result.topics[1].spike_ratio == pytest.approx(9 / 9)


def test_category_filter_and_limit(db_session, topics):
    assert find_trending_topics(db_session, 24, 10, 1, category="finance").topics[0].topic_name == "Quiet"
    assert len(find_trending_topics(db_session, 24, 1, 5).topics) == 1


def test_no_baseline_ranks_by_volume(db_session, topics):
    # Everything scraped "just now": no history to compare against.
    db_session.query(Content).update({Content.scraped_at: NOW - timedelta(hours=3)})
    db_session.commit()

    result = find_trending_topics(db_session, hours=24, limit=10, min_posts=5)

    assert result.baseline_windows_used == 0
    assert [item.topic_name for item in result.topics] == ["Spiking", "Steady"]
    assert all(item.spike_ratio is None and item.sentiment_shift is None for item in result.topics)


def test_trending_endpoint(client, topics):
    body = client.get("/api/v1/analytics/trending?hours=24&limit=5").json()
    assert body["topics"][0]["topic_name"] == "Spiking"
    assert client.get("/api/v1/analytics/trending?hours=100").status_code == 422


def test_topicless_old_posts_do_not_extend_the_baseline(db_session, topics):
    db_session.add(Content(
        source="manual", source_post_id="old", author="a", text="t", url="https://example.com",
        language="en", published_at=NOW - timedelta(days=100), scraped_at=NOW - timedelta(days=100),
    ))
    db_session.commit()

    assert find_trending_topics(db_session, hours=24, limit=10, min_posts=5).baseline_windows_used == 4
