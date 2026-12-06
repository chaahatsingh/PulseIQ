from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Content, ContentSentiment, Topic
from app.schemas.sentiment import SENTIMENT_LABELS, TopicSentimentSummary


def get_topic_sentiment_summary(db: Session, topic: Topic) -> TopicSentimentSummary:
    total_content = db.query(func.count(Content.id)).filter(Content.topic_id == topic.id).scalar()

    # One grouped query: count and score sum per label for this topic.
    rows = (
        db.query(ContentSentiment.label, func.count(), func.sum(ContentSentiment.score))
        .join(Content)
        .filter(Content.topic_id == topic.id)
        .group_by(ContentSentiment.label)
        .all()
    )
    counts = {label: 0 for label in SENTIMENT_LABELS}
    score_total = 0.0
    for label, count, score_sum in rows:
        counts[label] = count
        score_total += score_sum or 0.0

    scored_content = sum(counts.values())
    percentages = {
        label: round(100 * count / scored_content, 1) if scored_content else 0.0
        for label, count in counts.items()
    }
    return TopicSentimentSummary(
        topic_id=topic.id,
        topic_name=topic.name,
        total_content=total_content,
        scored_content=scored_content,
        counts=counts,
        percentages=percentages,
        average_score=round(score_total / scored_content, 4) if scored_content else None,
    )
