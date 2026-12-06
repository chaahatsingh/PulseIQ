from sqlalchemy.orm import Session

from app.crud.content import content_list_query
from app.models import Content, Topic
from app.schemas.topic import TopicCreate


def create_topic(db: Session, topic: TopicCreate) -> Topic:
    db_topic = Topic(**topic.model_dump())
    db.add(db_topic)
    db.commit()
    db.refresh(db_topic)
    return db_topic


def get_topic_by_id(db: Session, topic_id: int) -> Topic | None:
    return db.get(Topic, topic_id)


def get_topic_by_name(db: Session, name: str) -> Topic | None:
    return db.query(Topic).filter(Topic.name == name).first()


def get_all_topics(db: Session, category: str | None = None) -> list[Topic]:
    query = db.query(Topic)
    if category:
        query = query.filter(Topic.category == category)
    return query.order_by(Topic.name).all()


def get_or_create_topic(db: Session, name: str, category: str) -> Topic:
    """Return the topic with this name, creating it (without committing) if needed."""
    topic = get_topic_by_name(db, name)
    if topic is None:
        topic = Topic(name=name, category=category)
        db.add(topic)
        db.flush()  # assigns topic.id so content rows can reference it
    return topic


def get_content_for_topic(
    db: Session, topic_id: int, skip: int = 0, limit: int = 50, sentiment_label: str | None = None
) -> list[Content]:
    return (
        content_list_query(db, sentiment_label)
        .filter(Content.topic_id == topic_id)
        .offset(skip)
        .limit(limit)
        .all()
    )
