"""
Event ORM model.

Represents a detected event in the video (bounce, serve, etc.).
Events are produced by the vision pipeline and consumed by the rule engine.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id = Column(String, ForeignKey("videos.id"), nullable=False)

    # Event identification
    event_type = Column(String, nullable=False)  # BOUNCE, SERVE, HIT, etc.

    # Temporal location
    frame_id = Column(Integer, nullable=False)
    timestamp = Column(Float, nullable=False)  # seconds from video start

    # Spatial location in court coordinates (meters)
    court_x = Column(Float, nullable=True)
    court_y = Column(Float, nullable=True)

    # Spatial location in image coordinates (pixels)
    image_x = Column(Float, nullable=True)
    image_y = Column(Float, nullable=True)

    # Confidence scores from the vision pipeline
    detection_confidence = Column(Float, nullable=True)
    tracking_confidence = Column(Float, nullable=True)
    event_confidence = Column(Float, nullable=True)  # How confident is the event detection itself

    # Additional structured data (trajectory points, ball bbox, etc.)
    metadata_json = Column(JSON, nullable=True)

    # Timestamps
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    video = relationship("Video", back_populates="events")
    decisions = relationship(
        "Decision", back_populates="event", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Event id={self.id} type={self.event_type} "
            f"frame={self.frame_id} confidence={self.event_confidence}>"
        )
