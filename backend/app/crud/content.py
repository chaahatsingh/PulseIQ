from sqlalchemy.orm import Query, Session, selectinload

from app.models import Content, ContentSentiment
from app.schemas.content import ContentCreate


def create_content(db: Session, content: ContentCreate) -> Content:
    db_content = Content(**content.model_dump())

    db.add(db_content)
    db.commit()
    db.refresh(db_content)

    return db_content


def get_content_by_id(db: Session, content_id: int) -> Content | None:
    return db.get(Content, content_id)


def get_content_by_source_post_id(db: Session, source_post_id: str) -> Content | None:
    return db.query(Content).filter(Content.source_post_id == source_post_id).first()


def content_list_query(db: Session, sentiment_label: str | None = None) -> Query:
    """Newest-first content with sentiment eager-loaded (one extra query for the whole page,
    instead of one per row), optionally filtered by sentiment label."""
    query = db.query(Content).options(selectinload(Content.sentiment))
    if sentiment_label is not None:
        query = query.join(Content.sentiment).filter(ContentSentiment.label == sentiment_label)
    return query.order_by(Content.published_at.desc())


def get_all_content(
    db: Session, skip: int = 0, limit: int = 50, sentiment_label: str | None = None
) -> list[Content]:
    return content_list_query(db, sentiment_label).offset(skip).limit(limit).all()
