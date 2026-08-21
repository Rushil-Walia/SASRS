"""
Video ORM model.

Represents an uploaded video and its processing state.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
import enum

from .database import Base


class VideoStatus(str, enum.Enum):
    """Processing lifecycle states for a video."""
    UPLOADED = "UPLOADED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Video(Base):
    __tablename__ = "videos"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    status = Column(SAEnum(VideoStatus), default=VideoStatus.UPLOADED, nullable=False)

    # Video metadata
    fps = Column(Float, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    total_frames = Column(Integer, nullable=True)

    # Processing metadata
    processing_fps = Column(Float, nullable=True)
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    error_message = Column(String, nullable=True)

    # Court calibration confidence for this video
    calibration_confidence = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    events = relationship("Event", back_populates="video", cascade="all, delete-orphan")
    decisions = relationship(
        "Decision", back_populates="video", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Video id={self.id} filename={self.original_filename} status={self.status}>"
