"""
Decision ORM model.

Represents an officiating decision produced by the rule engine.
Decisions are always linked to an event and carry full explainability data.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id = Column(String, ForeignKey("videos.id"), nullable=False)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)

    # Decision output
    decision = Column(String, nullable=False)  # IN, OUT, FAULT, UNCERTAIN, LET, ACE
    classification = Column(String, nullable=True)  # CLEARLY_IN, ON_LINE, CLEARLY_OUT, UNCERTAIN
    rule_id = Column(String, nullable=False)  # e.g., TENNIS_BOUNDARY_RULE

    # Explainability
    explanation = Column(String, nullable=False)
    evidence = Column(JSON, nullable=True)  # landing_point, distances, target zone, etc.

    # Multi-level confidence
    ball_detection_confidence = Column(Float, nullable=True)
    tracking_confidence = Column(Float, nullable=True)
    calibration_confidence = Column(Float, nullable=True)
    bounce_detection_confidence = Column(Float, nullable=True)
    rule_confidence = Column(Float, nullable=True)
    final_confidence = Column(Float, nullable=True)

    # Confidence tier: HIGH, MEDIUM, LOW
    confidence_tier = Column(String, nullable=True)

    # Decision lifecycle
    status = Column(String, default="AI_GENERATED", nullable=False)
    # AI_GENERATED, CONFIRMED, OVERRIDDEN, FLAGGED

    # Evidence frame path
    evidence_frame_path = Column(String, nullable=True)

    # Timestamps
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    video = relationship("Video", back_populates="decisions")
    event = relationship("Event", back_populates="decisions")
    reviews = relationship(
        "Review", back_populates="decision", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Decision id={self.id} decision={self.decision} "
            f"confidence={self.final_confidence} tier={self.confidence_tier}>"
        )
