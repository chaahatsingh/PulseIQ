import json

import httpx
import pytest

from app.services.ml_client import MAX_TEXT_CHARS, MlServiceError, SentimentClient


def make_client(handler) -> SentimentClient:
    http = httpx.Client(base_url="http://ml", transport=httpx.MockTransport(handler))
    return SentimentClient(http_client=http)


def prediction(label="neutral", score=0.0):
    return {"label": label, "score": score, "probabilities": {"negative": 0.1, "neutral": 0.8, "positive": 0.1}}


def test_predict_parses_results_and_trims_long_text():
    sent = {}

    def handler(request):
        sent["texts"] = json.loads(request.content)["texts"]
        return httpx.Response(200, json={"model": "m", "results": [prediction("positive", 0.9)]})

    batch = make_client(handler).predict(["x" * (MAX_TEXT_CHARS + 500)])
    assert batch.model == "m"
    assert batch.results[0].label == "positive"
    assert len(sent["texts"][0]) == MAX_TEXT_CHARS


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, text="boom"),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"model": "m", "results": []}),  # count mismatch
        httpx.Response(200, json={"model": "m", "results": [prediction("happy")]}),  # bad label
    ],
)
def test_predict_raises_ml_service_error(response):
    with pytest.raises(MlServiceError):
        make_client(lambda request: response).predict(["text"])


def test_connection_error_becomes_ml_service_error():
    def handler(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(MlServiceError):
        make_client(handler).predict(["text"])
