import os
import re
from typing import Protocol

from app.schemas import SentimentResult

DEFAULT_MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
MAX_TOKENS = 256

_MENTION_PATTERN = re.compile(r"@[\w.\-]+")
_URL_PATTERN = re.compile(r"https?://\S+")


def preprocess(text: str) -> str:
    # The cardiffnlp models were trained with handles and links masked this way.
    text = _MENTION_PATTERN.sub("@user", text)
    text = _URL_PATTERN.sub("http", text)
    return " ".join(text.split())


class SentimentPredictor(Protocol):
    model_name: str

    def predict(self, texts: list[str]) -> list[SentimentResult]: ...


class TransformerSentimentModel:
    def __init__(self, model_name: str | None = None):
        # Imported here so the API and its tests can load without torch installed.
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self.model_name = model_name or os.getenv("SENTIMENT_MODEL_NAME", DEFAULT_MODEL_NAME)
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        # This repo only ships pytorch_model.bin on main. Without use_safetensors=False,
        # transformers also tries to fetch a .safetensors copy from a Hub conversion PR,
        # which hung indefinitely in testing.
        self._model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name, use_safetensors=False
        )
        self._model.eval()
        self._labels = [
            self._model.config.id2label[index].lower()
            for index in range(self._model.config.num_labels)
        ]

    def predict(self, texts: list[str]) -> list[SentimentResult]:
        inputs = self._tokenizer(
            [preprocess(text) for text in texts],
            padding=True,
            truncation=True,
            max_length=MAX_TOKENS,
            return_tensors="pt",
        )
        with self._torch.inference_mode():
            logits = self._model(**inputs).logits
        probability_rows = self._torch.softmax(logits, dim=-1).tolist()

        results = []
        for row in probability_rows:
            probabilities = {label: round(p, 4) for label, p in zip(self._labels, row)}
            results.append(
                SentimentResult(
                    label=max(probabilities, key=probabilities.get),
                    score=round(probabilities["positive"] - probabilities["negative"], 4),
                    probabilities=probabilities,
                )
            )
        return results
