"""
Events API routes.

Provides access to detected events for a video.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.api.deps import get_db
from backend.app.schemas.event import EventResponse, EventListResponse
from backend.app.models.event import Event
from backend.app.core.exceptions import VideoNotFoundError
from backend.app.services.video_service import VideoService

router = APIRouter()


@router.get("/videos/{video_id}/events", response_model=EventListResponse)
async def get_video_events(
    video_id: str,
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    min_confidence: Optional[float] = Query(None, description="Minimum event confidence"),
    db: Session = Depends(get_db),
):
    """
    Get all detected events for a video.

    Optionally filter by event type or minimum confidence.
    """
    # Verify video exists
    try:
        VideoService.get_video(db, video_id)
    except VideoNotFoundError:
        raise HTTPException(status_code=404, detail=f"Video not found: {video_id}")

    query = db.query(Event).filter(Event.video_id == video_id)

    if event_type:
        query = query.filter(Event.event_type == event_type)

    if min_confidence is not None:
        query = query.filter(Event.event_confidence >= min_confidence)

    events = query.order_by(Event.timestamp).all()

    return EventListResponse(
        events=[EventResponse.model_validate(e) for e in events],
        total=len(events),
    )
