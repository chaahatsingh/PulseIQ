from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud.content import (
    create_content,
    get_all_content,
    get_content_by_id,
    get_content_by_source_post_id,
)
from app.db.dependencies import get_db
from app.schemas.content import ContentCreate, ContentResponse
from app.schemas.sentiment import SentimentLabel

router = APIRouter(prefix="/content", tags=["content"])


@router.post("", response_model=ContentResponse, status_code=status.HTTP_201_CREATED)
def create_content_endpoint(content: ContentCreate, db: Session = Depends(get_db)):
    # Scrapers will re-see the same posts, so reject duplicates with a clear 409
    # instead of letting the unique constraint raise a 500.
    if get_content_by_source_post_id(db, content.source_post_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Content with this source_post_id already exists",
        )
    return create_content(db, content)


@router.get("", response_model=list[ContentResponse])
def list_content_endpoint(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    sentiment: SentimentLabel | None = Query(None, description="Only content with this sentiment"),
    db: Session = Depends(get_db),
):
    return get_all_content(db, skip=skip, limit=limit, sentiment_label=sentiment)


@router.get("/{content_id}", response_model=ContentResponse)
def get_content_endpoint(content_id: int, db: Session = Depends(get_db)):
    content = get_content_by_id(db, content_id)
    if content is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content not found")
    return content
