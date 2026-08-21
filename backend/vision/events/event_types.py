"""
Event type definitions for the vision layer.

These are the raw events detected by the vision pipeline
before any rule evaluation.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any


class EventType(str, Enum):
    """Types of events the vision system can detect."""
    BOUNCE = "BOUNCE"
    HIT = "HIT"
    SERVE = "SERVE"
    NET_CONTACT = "NET_CONTACT"


class BounceConfidence(str, Enum):
    """Confidence levels for bounce detection."""
    CONFIRMED = "CONFIRMED"     # Strong trajectory evidence
    PROBABLE = "PROBABLE"       # Moderate evidence
    UNCERTAIN = "UNCERTAIN"     # Weak evidence


@dataclass
class VisionEvent:
    """
    An event detected by the vision pipeline.

    This is a pure CV output — no rules have been applied.
    The rule engine consumes these events.
    """
    event_type: EventType
    frame_id: int
    timestamp: float  # seconds from video start

    # Image coordinates (pixels)
    image_x: float
    image_y: float

    # Court coordinates (meters) — set after calibration mapping
    court_x: Optional[float] = None
    court_y: Optional[float] = None

    # Confidence scores
    detection_confidence: float = 0.0   # Ball detection confidence at this frame
    tracking_confidence: float = 0.0    # Overall tracking quality
    event_confidence: float = 0.0       # How confident the event detection itself is
    bounce_confidence: Optional[BounceConfidence] = None

    # Additional data (trajectory snapshot, velocities, etc.)
    metadata: Dict[str, Any] = field(default_factory=dict)
