from datetime import datetime

import pytest

from app.models import Content, ContentSentiment, Topic


@pytest.fixture
def seeded(db_session):
    """Topic with 4 posts: positive (0.8), negative (-0.6), negative (-0.4), and one unscored."""
    topic = Topic(name="Tech", category="technology")
    db_session.add(topic)
    db_session.flush()

    scores = [("positive", 0.8), ("negative", -0.6), ("negative", -0.4), None]
    for index, sentiment in enumerate(scores):
        content = Content(
            source="test", source_post_id=f"post-{index}", author="a", text=f"text {index}",
            url="https://example.com", language="en",
            published_at=datetime(2026, 12, 1, hour=index), topic_id=topic.id,
        )
        db_session.add(content)
        db_session.flush()
        if sentiment:
            label, score = sentiment
            db_session.add(ContentSentiment(
                content_id=content.id, label=label, score=score,
                positive=0.1, neutral=0.1, negative=0.8, model_name="m",
            ))
    db_session.commit()
    return topic


def test_content_includes_sentiment_or_null(client, seeded):
    items = client.get("/api/v1/content").json()
    assert items[0]["sentiment"] is None  # newest = the unscored post
    assert items[1]["sentiment"]["label"] == "negative"
    assert items[1]["sentiment"]["model_name"] == "m"


def test_content_filter_by_sentiment(client, seeded):
    items = client.get("/api/v1/content", params={"sentiment": "negative"}).json()
    assert [item["sentiment"]["score"] for item in items] == [-0.4, -0.6]


def test_invalid_sentiment_filter_returns_422(client, seeded):
    assert client.get("/api/v1/content", params={"sentiment": "happy"}).status_code == 422


def test_topic_content_filter_by_sentiment(client, seeded):
    items = client.get(f"/api/v1/topics/{seeded.id}/content", params={"sentiment": "positive"}).json()
    assert len(items) == 1 and items[0]["sentiment"]["label"] == "positive"


def test_topic_sentiment_summary(client, seeded):
    body = client.get(f"/api/v1/topics/{seeded.id}/sentiment").json()
    assert body["topic_name"] == "Tech"
    assert (body["total_content"], body["scored_content"]) == (4, 3)
    assert body["counts"] == {"negative": 2, "neutral": 0, "positive": 1}
    assert body["percentages"] == {"negative": 66.7, "neutral": 0.0, "positive": 33.3}
    assert body["average_score"] == pytest.approx(-0.0667)


def test_topic_sentiment_summary_with_nothing_scored(client, db_session):
    topic = Topic(name="Empty", category="general")
    db_session.add(topic)
    db_session.commit()
    body = client.get(f"/api/v1/topics/{topic.id}/sentiment").json()
    assert body["scored_content"] == 0
    assert body["average_score"] is None


def test_missing_topic_sentiment_returns_404(client, db_session):
    assert client.get("/api/v1/topics/999/sentiment").status_code == 404
