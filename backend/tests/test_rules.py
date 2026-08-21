"""
Unit tests for the tennis rule engine.

Tests the core rule logic with known court positions — verifying
that the rule engine produces correct IN/OUT decisions
independently of any CV pipeline.
"""

import pytest
from backend.rules.base import EventContext, DecisionLabel, BoundaryClassification
from backend.rules.tennis.engine import TennisRuleEngine
from backend.rules.tennis.boundary_rules import TennisBoundaryRule
from backend.rules.tennis.serve_rules import TennisServeRule
from backend.rules.tennis.bounce_rules import TennisBounceRule
from backend.rules.tennis.court_geometry import (
    SINGLES_COURT,
    DOUBLES_COURT,
    SERVICE_BOX_DEUCE_FAR,
    DOUBLES_ALLEY,
    SINGLES_WIDTH,
    FULL_LENGTH,
    HALF_LENGTH,
)


class TestTennisBoundaryRule:
    """Test the main IN/OUT boundary rule."""

    def setup_method(self):
        self.rule = TennisBoundaryRule()

    def _event(self, court_x: float, court_y: float, **kwargs) -> EventContext:
        defaults = {
            "event_type": "BOUNCE",
            "court_x": court_x,
            "court_y": court_y,
            "ball_uncertainty": 0.02,
            "detection_confidence": 0.95,
            "tracking_confidence": 0.90,
            "calibration_confidence": 0.90,
            "event_confidence": 0.85,
        }
        defaults.update(kwargs)
        return EventContext(**defaults)

    def test_clearly_in_center_court(self):
        """Ball landing dead center of the court should be clearly IN."""
        event = self._event(
            court_x=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
            court_y=FULL_LENGTH / 2,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.IN
        assert decision.classification == BoundaryClassification.CLEARLY_IN
        assert decision.confidence > 0.85

    def test_clearly_out_wide_left(self):
        """Ball far outside the left singles sideline should be clearly OUT."""
        event = self._event(court_x=-0.5, court_y=FULL_LENGTH / 2)
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.OUT
        assert decision.classification == BoundaryClassification.CLEARLY_OUT

    def test_clearly_out_beyond_baseline(self):
        """Ball beyond the baseline should be clearly OUT."""
        event = self._event(
            court_x=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
            court_y=FULL_LENGTH + 1.0,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.OUT
        assert decision.classification == BoundaryClassification.CLEARLY_OUT

    def test_on_the_line_is_in(self):
        """Ball touching the line should be IN (ITF rules)."""
        # Place ball right on the singles sideline
        event = self._event(
            court_x=DOUBLES_ALLEY,
            court_y=FULL_LENGTH / 2,
        )
        decision = self.rule.evaluate(event)
        # Should be IN or ON_LINE (both map to IN decision)
        assert decision.decision == DecisionLabel.IN

    def test_low_calibration_returns_uncertain(self):
        """Low calibration confidence should yield UNCERTAIN."""
        event = self._event(
            court_x=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
            court_y=FULL_LENGTH / 2,
            calibration_confidence=0.2,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.UNCERTAIN

    def test_evidence_contains_required_fields(self):
        """Decision evidence should contain all required fields."""
        event = self._event(court_x=5.0, court_y=10.0)
        decision = self.rule.evaluate(event)
        assert "landing_point" in decision.evidence
        assert "target_zone" in decision.evidence
        assert "signed_distance_to_boundary" in decision.evidence
        assert "contact_radius" in decision.evidence
        assert len(decision.explanation) > 0

    def test_doubles_alley_is_out_for_singles(self):
        """Ball in the doubles alley should be OUT for singles court zone."""
        event = self._event(court_x=0.5, court_y=FULL_LENGTH / 2)
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.OUT


class TestTennisServeRule:
    """Test the serve service box validation rule."""

    def setup_method(self):
        self.rule = TennisServeRule()

    def _serve_event(self, court_x, court_y, serving_side=None, server_player=None):
        return EventContext(
            event_type="BOUNCE",
            court_x=court_x,
            court_y=court_y,
            game_context="SERVE",
            serving_side=serving_side,
            server_player=server_player,
            ball_uncertainty=0.02,
            detection_confidence=0.90,
            tracking_confidence=0.85,
            calibration_confidence=0.90,
            event_confidence=0.80,
        )

    def test_serve_in_correct_box(self):
        """Serve landing in the correct service box should be IN."""
        # Center of the far deuce service box
        box = SERVICE_BOX_DEUCE_FAR
        cx = (box.x_min + box.x_max) / 2
        cy = (box.y_min + box.y_max) / 2
        event = self._serve_event(cx, cy, "DEUCE", 1)
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.IN

    def test_serve_outside_box_is_fault(self):
        """Serve landing outside the service box should be FAULT."""
        event = self._serve_event(
            court_x=DOUBLES_ALLEY + SINGLES_WIDTH / 2,
            court_y=0.5,  # Near the far baseline, outside service box
            serving_side="DEUCE",
            server_player=1,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.FAULT

    def test_serve_rule_only_applies_in_serve_context(self):
        """Should not apply during a rally."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=5.0,
            court_y=10.0,
            game_context="RALLY",
            calibration_confidence=0.9,
        )
        assert not self.rule.applies_to(event)


class TestTennisBounceRule:
    """Test bounce validation rule."""

    def setup_method(self):
        self.rule = TennisBounceRule()

    def test_bounce_on_singles_court(self):
        """Bounce on the singles court should be IN."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=DOUBLES_ALLEY + 1.0,
            court_y=FULL_LENGTH / 2,
            event_confidence=0.85,
            calibration_confidence=0.9,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.IN

    def test_bounce_off_court(self):
        """Bounce outside the court should be OUT."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=-2.0,
            court_y=-2.0,
            event_confidence=0.85,
            calibration_confidence=0.9,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.OUT

    def test_low_confidence_bounce_is_uncertain(self):
        """Bounce with very low event confidence should be UNCERTAIN."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=5.0,
            court_y=10.0,
            event_confidence=0.1,
            calibration_confidence=0.9,
        )
        decision = self.rule.evaluate(event)
        assert decision.decision == DecisionLabel.UNCERTAIN


class TestTennisRuleEngine:
    """Test the full rule engine orchestration."""

    def setup_method(self):
        self.engine = TennisRuleEngine()

    def test_rally_bounce_gets_boundary_decision(self):
        """A rally bounce should produce a primary boundary decision."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=DOUBLES_ALLEY + 2.0,
            court_y=10.0,
            ball_uncertainty=0.02,
            detection_confidence=0.95,
            tracking_confidence=0.90,
            calibration_confidence=0.90,
            event_confidence=0.85,
            game_context="RALLY",
        )
        decision = self.engine.get_primary_decision(event)
        assert decision.rule_id == "TENNIS_BOUNDARY_RULE"
        assert decision.decision in [DecisionLabel.IN, DecisionLabel.OUT, DecisionLabel.UNCERTAIN]

    def test_serve_bounce_gets_serve_decision(self):
        """A serve bounce should produce a primary serve decision."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=DOUBLES_ALLEY + 2.0,
            court_y=HALF_LENGTH - 3.0,
            ball_uncertainty=0.02,
            detection_confidence=0.90,
            tracking_confidence=0.85,
            calibration_confidence=0.90,
            event_confidence=0.80,
            game_context="SERVE",
            serving_side="DEUCE",
            server_player=1,
        )
        decision = self.engine.get_primary_decision(event)
        assert decision.rule_id == "TENNIS_SERVE_SERVICE_BOX"

    def test_evaluate_returns_multiple_decisions(self):
        """All applicable rules should fire and return decisions."""
        event = EventContext(
            event_type="BOUNCE",
            court_x=5.0,
            court_y=10.0,
            ball_uncertainty=0.02,
            detection_confidence=0.90,
            tracking_confidence=0.85,
            calibration_confidence=0.90,
            event_confidence=0.85,
            game_context="RALLY",
        )
        decisions = self.engine.evaluate(event)
        # Should get at least boundary and bounce rules
        assert len(decisions) >= 2
        rule_ids = [d.rule_id for d in decisions]
        assert "TENNIS_BOUNDARY_RULE" in rule_ids
        assert "TENNIS_BOUNCE_VALIDATION" in rule_ids


class TestCourtGeometry:
    """Test court zone geometry calculations."""

    def test_singles_court_contains_center(self):
        """Center of the court should be inside singles zone."""
        center_x = DOUBLES_ALLEY + SINGLES_WIDTH / 2
        center_y = FULL_LENGTH / 2
        assert SINGLES_COURT.contains(center_x, center_y)

    def test_singles_court_excludes_doubles_alley(self):
        """Doubles alley should be outside singles zone."""
        assert not SINGLES_COURT.contains(0.5, FULL_LENGTH / 2)

    def test_distance_to_boundary_negative_inside(self):
        """Distance should be negative for points inside the zone."""
        center_x = DOUBLES_ALLEY + SINGLES_WIDTH / 2
        center_y = FULL_LENGTH / 2
        dist = SINGLES_COURT.distance_to_boundary(center_x, center_y)
        assert dist < 0

    def test_distance_to_boundary_positive_outside(self):
        """Distance should be positive for points outside the zone."""
        dist = SINGLES_COURT.distance_to_boundary(-1.0, -1.0)
        assert dist > 0


class TestConfidenceReport:
    """Test the multi-level confidence computation."""

    def test_high_confidence_tier(self):
        """All high scores should produce HIGH tier."""
        from backend.app.schemas.confidence import ConfidenceReport, ConfidenceTier
        report = ConfidenceReport.compute(
            ball_detection=0.95,
            tracking=0.92,
            court_calibration=0.98,
            bounce_detection=0.90,
            rule_evaluation=0.95,
        )
        assert report.tier == ConfidenceTier.HIGH
        assert report.final > 0.85

    def test_low_single_score_pulls_down(self):
        """A single very low score should prevent HIGH tier."""
        from backend.app.schemas.confidence import ConfidenceReport, ConfidenceTier
        report = ConfidenceReport.compute(
            ball_detection=0.20,  # Very low
            tracking=0.95,
            court_calibration=0.98,
            bounce_detection=0.95,
            rule_evaluation=0.95,
        )
        assert report.tier != ConfidenceTier.HIGH

    def test_all_low_scores_produce_low_tier(self):
        """All low scores should produce LOW tier."""
        from backend.app.schemas.confidence import ConfidenceReport, ConfidenceTier
        report = ConfidenceReport.compute(
            ball_detection=0.3,
            tracking=0.2,
            court_calibration=0.3,
            bounce_detection=0.2,
            rule_evaluation=0.3,
        )
        assert report.tier == ConfidenceTier.LOW
