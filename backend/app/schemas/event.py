"""
Event Pydantic schemas for API response validation.
"""

from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel


class EventResponse(BaseModel):
    """A detected event in the video."""
    id: str
    video_id: str
    event_type: str  # BOUNCE, SERVE, HIT, etc.

    # Temporal
    frame_id: int
    timestamp: float  # seconds

    # Spatial — court coordinates (meters from court origin)
    court_x: Optional[float] = None
    court_y: Optional[float] = None

    # Spatial — image coordinates (pixels)
    image_x: Optional[float] = None
    image_y: Optional[float] = None

    # Confidence scores from vision pipeline
    detection_confidence: Optional[float] = None
    tracking_confidence: Optional[float] = None
    event_confidence: Optional[float] = None

    # Extra metadata (trajectory points, etc.)
    metadata_json: Optional[Dict[str, Any]] = None

    created_at: datetime

    model_config = {"from_attributes": True}


class EventListResponse(BaseModel):
    """List of events for a video."""
    events: List[EventResponse]
    total: int
