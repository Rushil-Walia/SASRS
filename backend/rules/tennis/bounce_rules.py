"""
Tennis bounce rules — bounce event validation.

Classifies bounce events based on their confidence level
and court position.
"""

from backend.rules.base import Rule, RuleDecision, EventContext, DecisionLabel, BoundaryClassification
from backend.rules.tennis.court_geometry import SINGLES_COURT, DOUBLES_COURT


class TennisBounceRule(Rule):
    """
    Validates bounce events and classifies them.

    This rule checks:
    1. Is the bounce detection itself reliable?
    2. Is the bounce on the correct side of the court?
    """

    @property
    def rule_id(self) -> str:
        return "TENNIS_BOUNCE_VALIDATION"

    @property
    def sport(self) -> str:
        return "tennis"

    def applies_to(self, event: EventContext) -> bool:
        """Applies to all BOUNCE events."""
        return event.event_type == "BOUNCE"

    def evaluate(self, event: EventContext) -> RuleDecision:
        """Validate the bounce event."""
        x = event.court_x
        y = event.court_y

        # Check if bounce detection confidence is acceptable
        if event.event_confidence < 0.3:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.UNCERTAIN,
                classification=BoundaryClassification.UNCERTAIN,
                confidence=event.event_confidence,
                explanation=(
                    f"Bounce detection confidence is too low ({event.event_confidence:.2f}). "
                    "Cannot reliably confirm a bounce occurred at this location."
                ),
                evidence={
                    "court_position": [round(x, 4), round(y, 4)],
                    "event_confidence": round(event.event_confidence, 4),
                },
            )

        # Check if bounce is on the court
        is_on_singles = SINGLES_COURT.contains(x, y)
        is_on_doubles = DOUBLES_COURT.contains(x, y)

        if is_on_singles:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.IN,
                classification=BoundaryClassification.CLEARLY_IN,
                confidence=min(0.95, event.event_confidence),
                explanation="Bounce confirmed within the singles court boundaries.",
                evidence={
                    "court_position": [round(x, 4), round(y, 4)],
                    "on_singles_court": True,
                    "on_doubles_court": True,
                },
            )
        elif is_on_doubles:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.IN,
                classification=BoundaryClassification.CLEARLY_IN,
                confidence=min(0.90, event.event_confidence),
                explanation="Bounce confirmed within the doubles court boundaries.",
                evidence={
                    "court_position": [round(x, 4), round(y, 4)],
                    "on_singles_court": False,
                    "on_doubles_court": True,
                },
            )
        else:
            return RuleDecision(
                rule_id=self.rule_id,
                decision=DecisionLabel.OUT,
                classification=BoundaryClassification.CLEARLY_OUT,
                confidence=min(0.95, event.event_confidence),
                explanation="Bounce detected outside the court boundaries.",
                evidence={
                    "court_position": [round(x, 4), round(y, 4)],
                    "on_singles_court": False,
                    "on_doubles_court": False,
                },
            )
