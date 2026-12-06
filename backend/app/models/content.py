from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base



def utc_now() -> datetime:
    # Naive UTC timestamp, matching the existing timezone-less column.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Content(Base):
    __tablename__ = "content"

    id: Mapped[int] = mapped_column(primary_key=True)

    source: Mapped[str] = mapped_column(String(50))

    source_post_id: Mapped[str] = mapped_column(String(255), unique=True)

    author: Mapped[str] = mapped_column(String(255))

    text: Mapped[str] = mapped_column(Text)

    url: Mapped[str] = mapped_column(String(500))

    language: Mapped[str] = mapped_column(String(20))

    published_at: Mapped[datetime]

    scraped_at: Mapped[datetime] = mapped_column(default=utc_now)
    
    topic_id: Mapped[int | None] = mapped_column(
    ForeignKey("topics.id"),
    nullable=True,
 )
    topic: Mapped["Topic"] = relationship(
    back_populates="contents"
    )

    sentiment: Mapped["ContentSentiment | None"] = relationship(
        back_populates="content",
        cascade="all, delete-orphan",
    )
