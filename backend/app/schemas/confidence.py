"""
Confidence Pydantic schemas.

Multi-level confidence model per the SASRS specification.
"""

import enum
from typing import Optional
from pydantic import BaseModel, Field


class ConfidenceTier(str, enum.Enum):
    """Confidence tier determines automation level."""
    HIGH = "HIGH"          # Automatically issue decision
    MEDIUM = "MEDIUM"      # Issue decision with review recommendation
    LOW = "LOW"            # Mark as inconclusive, request human review


class ConfidenceReport(BaseModel):
    """
    Multi-level confidence breakdown.

    Each component in the pipeline contributes its own confidence score.
    The final confidence is a weighted aggregate.
    """
    ball_detection: float = Field(
        ge=0.0, le=1.0,
        description="Confidence of the ball detection model at the event frame",
    )
    tracking: float = Field(
        ge=0.0, le=1.0,
        description="Confidence of the ball tracker (continuity, interpolation quality)",
    )
    court_calibration: float = Field(
        ge=0.0, le=1.0,
        description="Quality of the court homography calibration",
    )
    bounce_detection: float = Field(
        ge=0.0, le=1.0,
        description="Confidence that a bounce actually occurred at this location",
    )
    rule_evaluation: float = Field(
        ge=0.0, le=1.0,
        description="Confidence of the rule engine evaluation (boundary distance vs. margin)",
    )
    final: float = Field(
        ge=0.0, le=1.0,
        description="Aggregate final confidence score",
    )
    tier: ConfidenceTier = Field(
        description="Confidence tier determining automation level",
    )

    @classmethod
    def compute(
        cls,
        ball_detection: float,
        tracking: float,
        court_calibration: float,
        bounce_detection: float,
        rule_evaluation: float,
        high_threshold: float = 0.85,
        medium_threshold: float = 0.65,
    ) -> "ConfidenceReport":
        """
        Compute the aggregate confidence and determine the tier.

        Uses a weighted geometric mean to ensure that any single weak
        component significantly pulls down the final score.
        """
        # Weights: court calibration and rule evaluation are most critical
        weights = {
            "ball_detection": 0.20,
            "tracking": 0.15,
            "court_calibration": 0.25,
            "bounce_detection": 0.15,
            "rule_evaluation": 0.25,
        }

        scores = {
            "ball_detection": ball_detection,
            "tracking": tracking,
            "court_calibration": court_calibration,
            "bounce_detection": bounce_detection,
            "rule_evaluation": rule_evaluation,
        }

        # Weighted geometric mean: exp(sum(w_i * ln(s_i)))
        import math
        log_sum = sum(
            w * math.log(max(s, 1e-6))  # clamp to avoid log(0)
            for (k, w), (_, s) in zip(weights.items(), scores.items())
        )
        final = math.exp(log_sum)
        final = max(0.0, min(1.0, final))  # clamp to [0, 1]

        # Determine tier
        if final >= high_threshold:
            tier = ConfidenceTier.HIGH
        elif final >= medium_threshold:
            tier = ConfidenceTier.MEDIUM
        else:
            tier = ConfidenceTier.LOW

        return cls(
            ball_detection=round(ball_detection, 4),
            tracking=round(tracking, 4),
            court_calibration=round(court_calibration, 4),
            bounce_detection=round(bounce_detection, 4),
            rule_evaluation=round(rule_evaluation, 4),
            final=round(final, 4),
            tier=tier,
        )
