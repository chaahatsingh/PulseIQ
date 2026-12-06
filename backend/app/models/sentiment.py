from datetime import datetime

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.content import utc_now


class ContentSentiment(Base):
    """Sentiment for one content row. Kept out of `content` so it can be re-scored
    with a different model without touching the scraped data."""

    __tablename__ = "content_sentiment"

    id: Mapped[int] = mapped_column(primary_key=True)

    # unique: at most one sentiment per content (one-to-one)
    content_id: Mapped[int] = mapped_column(
        ForeignKey("content.id", ondelete="CASCADE"), unique=True
    )

    label: Mapped[str] = mapped_column(String(10), index=True)  # negative | neutral | positive

    score: Mapped[float] = mapped_column(Float)  # P(positive) - P(negative), -1..1

    positive: Mapped[float] = mapped_column(Float)
    neutral: Mapped[float] = mapped_column(Float)
    negative: Mapped[float] = mapped_column(Float)

    model_name: Mapped[str] = mapped_column(String(255))

    analyzed_at: Mapped[datetime] = mapped_column(default=utc_now)

    content: Mapped["Content"] = relationship(back_populates="sentiment")
