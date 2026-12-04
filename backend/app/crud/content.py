from sqlalchemy.orm import Session

from app.models import Content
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


def get_all_content(db: Session, skip: int = 0, limit: int = 50) -> list[Content]:
    return (
        db.query(Content)
        .order_by(Content.published_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
