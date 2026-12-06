from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

MAX_TEXTS_PER_REQUEST = 64
MAX_TEXT_CHARS = 10_000  # payload guard only; the tokenizer truncates long texts anyway

SentimentLabel = Literal["negative", "neutral", "positive"]


class PredictRequest(BaseModel):
    texts: list[Annotated[str, StringConstraints(max_length=MAX_TEXT_CHARS)]] = Field(
        min_length=1, max_length=MAX_TEXTS_PER_REQUEST
    )


class SentimentResult(BaseModel):
    label: SentimentLabel
    # positive probability minus negative probability: -1 (very negative) .. +1 (very positive)
    score: float
    probabilities: dict[SentimentLabel, float]


class PredictResponse(BaseModel):
    model: str
    results: list[SentimentResult]
