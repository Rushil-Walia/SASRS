"""
Review ORM model.

Represents a human review of an AI-generated decision.
This supports the human-in-the-loop feedback architecture
for future model improvement.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class Review(Base):
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    decision_id = Column(String, ForeignKey("decisions.id"), nullable=False)

    # Human review data
    reviewer_action = Column(String, nullable=False)
    # CONFIRMED, OVERRIDDEN, FLAGGED

    human_label = Column(String, nullable=True)
    # The human's corrected label (e.g., "IN", "OUT") — only set if OVERRIDDEN

    feedback = Column(String, nullable=True)
    # Free-text feedback from the reviewer

    # Timestamps
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    decision = relationship("Decision", back_populates="reviews")

    def __repr__(self) -> str:
        return (
            f"<Review id={self.id} action={self.reviewer_action} "
            f"label={self.human_label}>"
        )
