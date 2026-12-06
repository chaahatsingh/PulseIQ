import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.model import preprocess
from app.schemas import MAX_TEXTS_PER_REQUEST, SentimentResult


class FakePredictor:
    model_name = "fake-model"

    def predict(self, texts):
        # "good" -> positive, "bad" -> negative, else neutral; enough to check wiring and order.
        results = []
        for text in texts:
            if "good" in text:
                label, score = "positive", 0.9
            elif "bad" in text:
                label, score = "negative", -0.9
            else:
                label, score = "neutral", 0.0
            probabilities = {"negative": 0.0, "neutral": 0.0, "positive": 0.0}
            probabilities[label] = 1.0
            results.append(SentimentResult(label=label, score=score, probabilities=probabilities))
        return results


@pytest.fixture
def client():
    with TestClient(create_app(predictor=FakePredictor())) as test_client:
        yield test_client


def test_health_reports_model(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model": "fake-model"}


def test_predict_returns_one_result_per_text_in_order(client):
    response = client.post("/predict", json={"texts": ["good day", "bad day", "a day"]})
    assert response.status_code == 200
    body = response.json()
    assert body["model"] == "fake-model"
    assert [r["label"] for r in body["results"]] == ["positive", "negative", "neutral"]


@pytest.mark.parametrize("texts", [[], ["x"] * (MAX_TEXTS_PER_REQUEST + 1)])
def test_predict_rejects_bad_batch_sizes(client, texts):
    assert client.post("/predict", json={"texts": texts}).status_code == 422


def test_preprocess_masks_mentions_and_links():
    text = "hey @alice.bsky.social  look https://example.com/x?y=1 now"
    assert preprocess(text) == "hey @user look http now"
