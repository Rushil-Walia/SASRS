"""
Video Pydantic schemas for API request/response validation.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class VideoUploadResponse(BaseModel):
    """Response after successful video upload."""
    id: str
    filename: str
    status: str
    message: str = "Video uploaded successfully"

    model_config = {"from_attributes": True}


class VideoResponse(BaseModel):
    """Full video details including processing metadata."""
    id: str
    filename: str
    original_filename: str
    status: str

    # Video metadata
    fps: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration_seconds: Optional[float] = None
    total_frames: Optional[int] = None

    # Processing metadata
    processing_fps: Optional[float] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    calibration_confidence: Optional[float] = None
    error_message: Optional[str] = None

    # Timestamps
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VideoStatusResponse(BaseModel):
    """Lightweight status check response."""
    id: str
    status: str
    processing_fps: Optional[float] = None
    calibration_confidence: Optional[float] = None
    error_message: Optional[str] = None
    total_events: int = 0
    total_decisions: int = 0

    model_config = {"from_attributes": True}


class VideoListResponse(BaseModel):
    """Paginated list of videos."""
    videos: List[VideoResponse]
    total: int
