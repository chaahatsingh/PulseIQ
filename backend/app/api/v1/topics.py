from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud.topic import create_topic, get_all_topics, get_content_for_topic, get_topic_by_id, get_topic_by_name
from app.db.dependencies import get_db
from app.schemas.content import ContentResponse
from app.schemas.topic import TopicCreate, TopicResponse

router = APIRouter(prefix="/topics", tags=["topics"])


@router.post("", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
def create_topic_endpoint(topic: TopicCreate, db: Session = Depends(get_db)):
    if get_topic_by_name(db, topic.name):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Topic with this name already exists")
    return create_topic(db, topic)


@router.get("", response_model=list[TopicResponse])
def list_topics_endpoint(category: str | None = None, db: Session = Depends(get_db)):
    return get_all_topics(db, category=category)


@router.get("/{topic_id}/content", response_model=list[ContentResponse])
def list_topic_content_endpoint(
    topic_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    if get_topic_by_id(db, topic_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    return get_content_for_topic(db, topic_id, skip=skip, limit=limit)
