"""
Tennis rule engine — orchestrates all tennis-specific rules.

Applies the appropriate rules based on event context and
produces a primary decision with aggregated confidence.
"""

from typing import List

from backend.rules.base import RuleEngine, RuleDecision, EventContext, DecisionLabel, BoundaryClassification
from backend.rules.tennis.boundary_rules import TennisBoundaryRule
from backend.rules.tennis.serve_rules import TennisServeRule
from backend.rules.tennis.bounce_rules import TennisBounceRule
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.rules.tennis")


class TennisRuleEngine(RuleEngine):
    """
    Tennis-specific rule engine.

    Evaluates all applicable tennis rules for a given event
    and produces a primary officiating decision.
    """

    def __init__(self):
        self.rules = [
            TennisBoundaryRule(),
            TennisServeRule(),
            TennisBounceRule(),
        ]

    def evaluate(self, event: EventContext) -> List[RuleDecision]:
        """
        Evaluate all applicable rules.

        Returns decisions from every rule that applies to this event.
        """
        decisions: List[RuleDecision] = []

        for rule in self.rules:
            if rule.applies_to(event):
                try:
                    decision = rule.evaluate(event)
                    decisions.append(decision)
                    logger.info(
                        "Rule %s evaluated: %s (%s, confidence=%.3f)",
                        rule.rule_id,
                        decision.decision.value,
                        decision.classification.value,
                        decision.confidence,
                    )
                except Exception as e:
                    logger.error(
                        "Rule %s failed: %s",
                        rule.rule_id,
                        str(e),
                    )
                    # Return UNCERTAIN on rule failure
                    decisions.append(
                        RuleDecision(
                            rule_id=rule.rule_id,
                            decision=DecisionLabel.UNCERTAIN,
                            classification=BoundaryClassification.UNCERTAIN,
                            confidence=0.0,
                            explanation=f"Rule evaluation failed: {str(e)}",
                        )
                    )

        if not decisions:
            logger.warning("No rules applied to event: %s", event.event_type)

        return decisions

    def get_primary_decision(self, event: EventContext) -> RuleDecision:
        """
        Get the single most relevant decision.

        Priority:
        1. If SERVE context → ServeRule decision
        2. If BOUNCE → BoundaryRule decision
        3. Fallback → highest confidence decision
        """
        decisions = self.evaluate(event)

        if not decisions:
            return RuleDecision(
                rule_id="TENNIS_NO_RULE",
                decision=DecisionLabel.UNCERTAIN,
                classification=BoundaryClassification.UNCERTAIN,
                confidence=0.0,
                explanation="No applicable tennis rule found for this event.",
            )

        # Priority selection
        if event.game_context == "SERVE":
            serve_decisions = [
                d for d in decisions if d.rule_id == "TENNIS_SERVE_SERVICE_BOX"
            ]
            if serve_decisions:
                return serve_decisions[0]

        boundary_decisions = [
            d for d in decisions if d.rule_id == "TENNIS_BOUNDARY_RULE"
        ]
        if boundary_decisions:
            return boundary_decisions[0]

        # Fallback: highest confidence
        return max(decisions, key=lambda d: d.confidence)
