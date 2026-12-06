from datetime import datetime, timedelta

import pytest

from app.models import Content, ContentSentiment, Topic

NOW = datetime(2026, 12, 10, 12, 0)


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    for module in ("app.services.overview.utc_now", "app.services.analytics.utc_now"):
        monkeypatch.setattr(module, lambda: NOW)


def add_post(db, topic, hours_ago, sentiment=None):
    content = Content(
        source="test", source_post_id=f"post-{db.query(Content).count()}", author="a", text=f"post {hours_ago}h",
        url="https://example.com", language="en", topic_id=topic.id,
        published_at=NOW - timedelta(hours=hours_ago), scraped_at=NOW - timedelta(days=5),
    )
    db.add(content)
    db.flush()
    if sentiment:
        label, score = sentiment
        db.add(ContentSentiment(
            content_id=content.id, label=label, score=score,
            positive=0.3, neutral=0.4, negative=0.3, model_name="m",
        ))


@pytest.fixture
def seeded(db_session):
    ai = Topic(name="AI", category="technology")
    chips = Topic(name="Chips", category="technology")
    btc = Topic(name="Bitcoin", category="finance")
    db_session.add_all([ai, chips, btc])
    db_session.flush()
    add_post(db_session, ai, 1, ("positive", 0.9))
    add_post(db_session, ai, 2, ("positive", 0.5))
    add_post(db_session, ai, 3, ("negative", -0.7))
    add_post(db_session, ai, 4)                           # unscored
    add_post(db_session, chips, 5, ("negative", -0.2))
    add_post(db_session, ai, 24 * 30, ("positive", 1.0))  # outside the 7-day window
    add_post(db_session, btc, 1, ("negative", -0.8))
    db_session.commit()


def test_module_overview(client, seeded):
    body = client.get("/api/v1/modules/technology?days=7").json()

    assert body["category"] == "technology"
    assert body["sentiment"]["total_content"] == 5
    assert body["sentiment"]["scored_content"] == 4
    assert body["sentiment"]["counts"] == {"negative": 2, "neutral": 0, "positive": 2}
    assert body["sentiment"]["average_score"] == pytest.approx((0.9 + 0.5 - 0.7 - 0.2) / 4)
    assert [topic["topic_name"] for topic in body["topics"]] == ["AI", "Chips"]  # busiest first
    assert body["topics"][0]["sentiment"]["total_content"] == 4
    assert len(body["daily_trend"]["buckets"]) == 7
    assert [post["sentiment"]["score"] for post in body["most_positive"]] == [0.9, 0.5]
    assert [post["sentiment"]["score"] for post in body["most_negative"]] == [-0.7, -0.2]


def test_module_notable_lists_exclude_wrong_polarity(client, db_session):
    topic = Topic(name="Only good", category="jobs")
    db_session.add(topic)
    db_session.flush()
    add_post(db_session, topic, 1, ("positive", 0.4))
    db_session.commit()

    body = client.get("/api/v1/modules/jobs").json()

    assert len(body["most_positive"]) == 1
    assert body["most_negative"] == []


def test_dashboard(client, seeded):
    body = client.get("/api/v1/dashboard?days=7").json()

    assert body["sentiment"]["total_content"] == 6
    assert [(item["category"], item["topic_count"]) for item in body["categories"]] == [
        ("technology", 2),
        ("finance", 1),
    ]
    assert body["categories"][1]["sentiment"]["average_score"] == pytest.approx(-0.8)
    assert body["trending"]["hours"] == 24


def test_empty_database_dashboard(client):
    body = client.get("/api/v1/dashboard").json()
    assert body["sentiment"]["total_content"] == 0
    assert body["sentiment"]["average_score"] is None
    assert body["categories"] == [] and body["trending"]["topics"] == []


@pytest.mark.parametrize("url", ["/api/v1/modules/nope", "/api/v1/modules/tech?days=0", "/api/v1/dashboard?days=91"])
def test_validation(client, seeded, url):
    assert client.get(url).status_code in (404, 422)
