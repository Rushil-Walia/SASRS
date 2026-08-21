"""
Tennis boundary rules — IN/OUT with uncertainty-aware decisions.

The core line-calling rule. Implements the ITF rule that the ball
is IN if ANY part of the ball touches the line.

Uses ball radius + detection uncertainty to make the decision:
- CLEARLY_IN: ball center well inside boundary
- ON_LINE: ball contact region overlaps a boundary line → IN
- CLEARLY_OUT: ball center + uncertainty fully outside boundary
- UNCERTAIN: insufficient confidence to decide
"""

from backend.rules.base import Rule, RuleDecision, EventContext, DecisionLabel, BoundaryClassification
from backend.rules.tennis.court_geometry import (
    SINGLES_COURT,
    BALL_RADIUS,
    CourtZone,
)
from backend.app.config import settings


class TennisBoundaryRule(Rule):
    """
    Evaluates whether a ball landing is IN or OUT.

    Algorithm:
    1. Get ball center in court coordinates (meters)
    2. Compute ball contact radius = ball_radius + detection_uncertainty
    3. Calculate distance from ball center to nearest boundary
    4. Compare distance vs. contact radius
    """

    def __init__(self, court_zone: CourtZone | None = None):
        self._court_zone = court_zone or SINGLES_COURT

    @property
    def rule_id(self) -> str:
        return "TENNIS_BOUNDARY_RULE"

    @property
    def sport(self) -> str:
        return "tennis"

    def applies_to(self, event: EventContext) -> bool:
        """Applies to any BOUNCE event during a rally."""
        return event.event_type == "BOUNCE"

    def evaluate(self, event: EventContext) -> RuleDecision:
        """
        Evaluate whether the ball landing is IN or OUT.

        The ball is IN if any part of it touches the line.
        """
        x = event.court_x
        y = event.court_y

        # Effective contact radius: ball radius + detection uncertainty + margin
        contact_radius = (
            BALL_RADIUS
            + event.ball_uncertainty
            + settings.boundary_uncertainty_margin
        )

        # Signed distance to boundary (negative = inside, positive = outside)
        signed_distance = self._court_zone.distance_to_boundary(x, y)
        distance_to_line = self._court_zone.distance_to_nearest_line(x, y)

        # Check if calibration confidence is too low
        if event.calibration_confidence < 0.4:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.UNCERTAIN,
                classification=BoundaryClassification.UNCERTAIN,
                confidence=event.calibration_confidence,
                explanation=(
                    "Court calibration confidence is too low "
                    f"({event.calibration_confidence:.2f}) to make a reliable boundary call."
                ),
                evidence=self._build_evidence(x, y, signed_distance, distance_to_line, contact_radius),
            )

        # Determine classification
        if signed_distance < -contact_radius:
            # Ball center + contact radius is fully inside the court
            classification = BoundaryClassification.CLEARLY_IN
            decision = DecisionLabel.IN
            rule_confidence = min(0.99, 0.85 + abs(signed_distance) * 0.1)
            explanation = (
                f"The ball landed clearly inside the court boundary. "
                f"Ball center was {abs(signed_distance):.3f}m inside the {self._court_zone.name} boundary."
            )

        elif signed_distance > contact_radius:
            # Ball center + contact radius is fully outside the court
            classification = BoundaryClassification.CLEARLY_OUT
            decision = DecisionLabel.OUT
            rule_confidence = min(0.99, 0.85 + signed_distance * 0.1)
            explanation = (
                f"The ball landed clearly outside the court boundary. "
                f"Ball center was {signed_distance:.3f}m outside the {self._court_zone.name} boundary."
            )

        elif distance_to_line <= contact_radius:
            # Ball contact region overlaps a boundary line → IN per ITF rules
            classification = BoundaryClassification.ON_LINE
            decision = DecisionLabel.IN
            rule_confidence = 0.80
            explanation = (
                f"The estimated ball contact region intersects the {self._court_zone.name} boundary line. "
                f"Distance to nearest line: {distance_to_line:.3f}m, "
                f"contact radius: {contact_radius:.3f}m. Ball is IN per ITF rules."
            )

        else:
            # Marginal case — cannot decide with certainty
            classification = BoundaryClassification.UNCERTAIN
            decision = DecisionLabel.UNCERTAIN
            rule_confidence = 0.5
            explanation = (
                f"The ball landed near the boundary but uncertainty is too high to make a definitive call. "
                f"Distance to boundary: {signed_distance:.3f}m, contact radius: {contact_radius:.3f}m."
            )

        return RuleDecision(
            rule_id=self.rule_id,
            decision=decision,
            classification=classification,
            confidence=rule_confidence,
            explanation=explanation,
            evidence=self._build_evidence(x, y, signed_distance, distance_to_line, contact_radius),
        )

    def _build_evidence(
        self,
        x: float,
        y: float,
        signed_distance: float,
        distance_to_line: float,
        contact_radius: float,
    ) -> dict:
        return {
            "landing_point": [round(x, 4), round(y, 4)],
            "target_zone": self._court_zone.name,
            "signed_distance_to_boundary": round(signed_distance, 4),
            "distance_to_nearest_line": round(distance_to_line, 4),
            "contact_radius": round(contact_radius, 4),
            "ball_radius": round(BALL_RADIUS, 4),
        }
