import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Content, ContentSentiment
from app.services.ml_client import SentimentClient

logger = logging.getLogger("pulseiq.sentiment")

BATCH_SIZE = 32


@dataclass
class ScoringResult:
    scored: int
    batches: int


def find_unscored_content(db: Session, limit: int) -> list[Content]:
    return (
        db.query(Content)
        .outerjoin(ContentSentiment)
        .filter(ContentSentiment.id.is_(None))
        .order_by(Content.id)
        .limit(limit)
        .all()
    )


def score_unscored_content(
    db: Session,
    client: SentimentClient,
    batch_size: int = BATCH_SIZE,
    max_items: int | None = None,
) -> ScoringResult:
    """Score content that has no sentiment yet, committing after each batch.

    Committed batches drop out of the "unscored" query, so a crash mid-run loses
    at most one batch and the next run resumes where this one stopped.
    """
    scored = batches = 0
    while max_items is None or scored < max_items:
        size = batch_size if max_items is None else min(batch_size, max_items - scored)
        contents = find_unscored_content(db, size)
        if not contents:
            break

        prediction_batch = client.predict([content.text for content in contents])
        for content, prediction in zip(contents, prediction_batch.results):
            db.add(
                ContentSentiment(
                    content_id=content.id,
                    label=prediction.label,
                    score=prediction.score,
                    positive=prediction.probabilities.get("positive", 0.0),
                    neutral=prediction.probabilities.get("neutral", 0.0),
                    negative=prediction.probabilities.get("negative", 0.0),
                    model_name=prediction_batch.model,
                )
            )
        db.commit()

        scored += len(contents)
        batches += 1
        logger.debug("Scored batch %d (%d items)", batches, len(contents))

    return ScoringResult(scored=scored, batches=batches)
