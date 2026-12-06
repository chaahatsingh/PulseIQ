from typing import Literal

import httpx
from pydantic import BaseModel, ValidationError

from app.config import settings

# The model only reads the first ~256 tokens; trimming keeps requests small.
MAX_TEXT_CHARS = 2000


class MlServiceError(Exception):
    pass


class SentimentPrediction(BaseModel):
    label: Literal["negative", "neutral", "positive"]
    score: float
    probabilities: dict[str, float]


class PredictionBatch(BaseModel):
    model: str
    results: list[SentimentPrediction]


class SentimentClient:
    def __init__(self, base_url: str | None = None, http_client: httpx.Client | None = None):
        # Generous timeout: the first request after startup can be slow on CPU.
        self._http = http_client or httpx.Client(
            base_url=base_url or settings.ml_service_url, timeout=60
        )

    def predict(self, texts: list[str]) -> PredictionBatch:
        try:
            response = self._http.post("/predict", json={"texts": [t[:MAX_TEXT_CHARS] for t in texts]})
            response.raise_for_status()
            batch = PredictionBatch.model_validate(response.json())
        except (httpx.HTTPError, ValidationError, ValueError) as error:
            raise MlServiceError(f"Sentiment prediction failed: {error}") from error

        if len(batch.results) != len(texts):
            raise MlServiceError(f"Expected {len(texts)} results, got {len(batch.results)}")
        return batch
