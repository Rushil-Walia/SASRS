"""
Decision Pydantic schemas for API response validation.
"""

from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel

from .confidence import ConfidenceReport


class DecisionResponse(BaseModel):
    """An officiating decision with full explainability."""
    id: str
    video_id: str
    event_id: str

    # Decision output
    decision: str         # IN, OUT, FAULT, UNCERTAIN, LET, ACE
    classification: Optional[str] = None  # CLEARLY_IN, ON_LINE, CLEARLY_OUT, UNCERTAIN
    rule_id: str          # e.g., TENNIS_BOUNDARY_RULE

    # Explainability
    explanation: str
    evidence: Optional[Dict[str, Any]] = None

    # Confidence breakdown
    ball_detection_confidence: Optional[float] = None
    tracking_confidence: Optional[float] = None
    calibration_confidence: Optional[float] = None
    bounce_detection_confidence: Optional[float] = None
    rule_confidence: Optional[float] = None
    final_confidence: Optional[float] = None
    confidence_tier: Optional[str] = None  # HIGH, MEDIUM, LOW

    # Lifecycle
    status: str  # AI_GENERATED, CONFIRMED, OVERRIDDEN, FLAGGED
    evidence_frame_path: Optional[str] = None

    created_at: datetime

    model_config = {"from_attributes": True}


class DecisionListResponse(BaseModel):
    """List of decisions for a video."""
    decisions: List[DecisionResponse]
    total: int
