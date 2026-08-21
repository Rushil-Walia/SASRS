"""
Review Pydantic schemas for human-in-the-loop feedback.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ReviewRequest(BaseModel):
    """Request to submit a human review of an AI decision."""
    reviewer_action: str = Field(
        ...,
        description="Action taken: CONFIRMED, OVERRIDDEN, or FLAGGED",
        pattern="^(CONFIRMED|OVERRIDDEN|FLAGGED)$",
    )
    human_label: Optional[str] = Field(
        None,
        description="Corrected label if overriding (e.g., 'IN', 'OUT')",
    )
    feedback: Optional[str] = Field(
        None,
        description="Free-text feedback from the reviewer",
    )


class ReviewResponse(BaseModel):
    """Response after submitting a review."""
    id: str
    decision_id: str
    reviewer_action: str
    human_label: Optional[str] = None
    feedback: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
