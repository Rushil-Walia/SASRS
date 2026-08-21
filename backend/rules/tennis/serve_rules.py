"""
Tennis serve rules — service box validation.

Evaluates whether a serve landing falls within the correct
diagonal service box.
"""

from backend.rules.base import Rule, RuleDecision, EventContext, DecisionLabel, BoundaryClassification
from backend.rules.tennis.court_geometry import (
    SERVICE_BOX_DEUCE_FAR,
    SERVICE_BOX_AD_FAR,
    SERVICE_BOX_DEUCE_NEAR,
    SERVICE_BOX_AD_NEAR,
    BALL_RADIUS,
    HALF_LENGTH,
    CourtZone,
)
from backend.app.config import settings


class TennisServeRule(Rule):
    """
    Evaluates whether a serve lands in the correct service box.

    For MVP: determines the target service box based on which half
    the ball lands in, and which side (deuce/ad) is specified
    in the event context.
    """

    @property
    def rule_id(self) -> str:
        return "TENNIS_SERVE_SERVICE_BOX"

    @property
    def sport(self) -> str:
        return "tennis"

    def applies_to(self, event: EventContext) -> bool:
        """Applies to BOUNCE events during a SERVE context."""
        return event.event_type == "BOUNCE" and event.game_context == "SERVE"

    def evaluate(self, event: EventContext) -> RuleDecision:
        """
        Evaluate whether the serve landed in the correct service box.
        """
        x = event.court_x
        y = event.court_y

        # Determine which service box to check
        target_box = self._get_target_service_box(event)
        if target_box is None:
            # Cannot determine target — use geometric heuristic
            target_box = self._infer_service_box(x, y)

        contact_radius = (
            BALL_RADIUS
            + event.ball_uncertainty
            + settings.boundary_uncertainty_margin
        )

        signed_distance = target_box.distance_to_boundary(x, y)
        distance_to_line = target_box.distance_to_nearest_line(x, y)

        if signed_distance < -contact_radius:
            # Clearly inside service box
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.IN,
                classification=BoundaryClassification.CLEARLY_IN,
                confidence=min(0.99, 0.85 + abs(signed_distance) * 0.15),
                explanation=(
                    f"The serve landed clearly inside the {target_box.name}."
                ),
                evidence=self._build_evidence(x, y, target_box, signed_distance),
            )

        elif signed_distance > contact_radius:
            # Clearly outside service box = FAULT
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.FAULT,
                classification=BoundaryClassification.CLEARLY_OUT,
                confidence=min(0.99, 0.85 + signed_distance * 0.15),
                explanation=(
                    f"The serve landed outside the {target_box.name}. "
                    f"Distance outside: {signed_distance:.3f}m."
                ),
                evidence=self._build_evidence(x, y, target_box, signed_distance),
            )

        elif distance_to_line <= contact_radius:
            # On the line — IN per rules
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.IN,
                classification=BoundaryClassification.ON_LINE,
                confidence=0.80,
                explanation=(
                    f"The serve landed on the line of the {target_box.name}. "
                    f"Ball is IN per ITF rules."
                ),
                evidence=self._build_evidence(x, y, target_box, signed_distance),
            )

        else:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.UNCERTAIN,
                classification=BoundaryClassification.UNCERTAIN,
                confidence=0.5,
                explanation=(
                    f"Serve landing near the {target_box.name} boundary — "
                    f"uncertainty too high for a definitive call."
                ),
                evidence=self._build_evidence(x, y, target_box, signed_distance),
            )

    def _get_target_service_box(self, event: EventContext) -> CourtZone | None:
        """Get the target service box from game context."""
        if event.serving_side is None or event.server_player is None:
            return None

        # Player 1 serves from near side, targets far boxes
        # Player 2 serves from far side, targets near boxes
        if event.server_player == 1:
            if event.serving_side == "DEUCE":
                return SERVICE_BOX_DEUCE_FAR
            else:
                return SERVICE_BOX_AD_FAR
        else:
            if event.serving_side == "DEUCE":
                return SERVICE_BOX_DEUCE_NEAR
            else:
                return SERVICE_BOX_AD_NEAR

    @staticmethod
    def _infer_service_box(x: float, y: float) -> CourtZone:
        """Infer which service box the ball landed in based on position."""
        if y < HALF_LENGTH:
            # Far side
            if x < 5.485:  # Left half
                return SERVICE_BOX_DEUCE_FAR
            else:
                return SERVICE_BOX_AD_FAR
        else:
            # Near side
            if x < 5.485:
                return SERVICE_BOX_AD_NEAR
            else:
                return SERVICE_BOX_DEUCE_NEAR

    @staticmethod
    def _build_evidence(
        x: float, y: float, target_box: CourtZone, signed_distance: float
    ) -> dict:
        return {
            "landing_point": [round(x, 4), round(y, 4)],
            "target_service_box": target_box.name,
            "distance_to_boundary": round(signed_distance, 4),
        }
