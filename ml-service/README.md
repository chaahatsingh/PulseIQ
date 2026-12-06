# PulseIQ ML Service

Sentiment scoring API. Model: `cardiffnlp/twitter-roberta-base-sentiment-latest`
(override with `SENTIMENT_MODEL_NAME`). Weights download on first start (~500 MB).

- `GET /health` → `{"status": "ok", "model": "..."}`
- `POST /predict` `{"texts": ["...", ...]}` (1–64 texts) →
  `{"model": "...", "results": [{"label": "positive|neutral|negative", "score": -1..1, "probabilities": {...}}]}`

`score` = P(positive) − P(negative).

Run: `docker compose up -d ml-service` (port 8001).
Tests: `docker compose run --rm ml-service pytest` (add `-e RUN_MODEL_TESTS=1` to test the real model).
