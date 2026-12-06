from datetime import datetime

import pytest

from app.models import Content, ContentSentiment
from app.score import run_scoring
from app.services.ml_client import MlServiceError, PredictionBatch, SentimentPrediction
from app.services.sentiment import score_unscored_content
from tests.conftest import TestingSessionLocal


class FakeSentimentClient:
    def __init__(self, fail_on_call: int | None = None):
        self.calls: list[list[str]] = []
        self.fail_on_call = fail_on_call

    def predict(self, texts):
        self.calls.append(texts)
        if self.fail_on_call == len(self.calls):
            raise MlServiceError("down")
        results = [
            SentimentPrediction(
                label="positive" if "good" in text else "negative",
                score=0.8 if "good" in text else -0.8,
                probabilities={"positive": 0.85, "neutral": 0.1, "negative": 0.05},
            )
            for text in texts
        ]
        return PredictionBatch(model="fake-model", results=results)


def add_content(db, count: int, text: str = "good news") -> list[Content]:
    contents = [
        Content(
            source="test",
            source_post_id=f"post-{db.query(Content).count() + index}",
            author="a",
            text=text,
            url="https://example.com",
            language="en",
            published_at=datetime(2026, 12, 1),
        )
        for index in range(count)
    ]
    db.add_all(contents)
    db.commit()
    return contents


def test_scores_all_unscored_content_in_batches(db_session):
    add_content(db_session, 5)
    client = FakeSentimentClient()

    result = score_unscored_content(db_session, client, batch_size=2)

    assert (result.scored, result.batches) == (5, 3)
    assert [len(call) for call in client.calls] == [2, 2, 1]
    sentiment = db_session.query(ContentSentiment).first()
    assert (sentiment.label, sentiment.score, sentiment.model_name) == ("positive", 0.8, "fake-model")
    assert sentiment.positive == 0.85


def test_already_scored_content_is_skipped(db_session):
    add_content(db_session, 2)
    score_unscored_content(db_session, FakeSentimentClient())
    add_content(db_session, 1, text="bad news")

    client = FakeSentimentClient()
    result = score_unscored_content(db_session, client)

    assert result.scored == 1
    assert client.calls == [["bad news"]]


def test_max_items_caps_the_run(db_session):
    add_content(db_session, 5)
    result = score_unscored_content(db_session, FakeSentimentClient(), batch_size=2, max_items=3)
    assert result.scored == 3
    assert db_session.query(ContentSentiment).count() == 3


def test_failure_keeps_committed_batches(db_session):
    add_content(db_session, 4)
    with pytest.raises(MlServiceError):
        score_unscored_content(db_session, FakeSentimentClient(fail_on_call=2), batch_size=2)
    db_session.rollback()
    assert db_session.query(ContentSentiment).count() == 2


def test_deleting_content_deletes_its_sentiment(db_session):
    [content] = add_content(db_session, 1)
    score_unscored_content(db_session, FakeSentimentClient())
    db_session.delete(content)
    db_session.commit()
    assert db_session.query(ContentSentiment).count() == 0


def test_run_scoring_returns_none_when_ml_service_fails(db_session):
    add_content(db_session, 1)
    result = run_scoring(
        session_factory=TestingSessionLocal,
        client_factory=lambda: FakeSentimentClient(fail_on_call=1),
    )
    assert result is None
