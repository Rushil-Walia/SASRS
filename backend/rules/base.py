"""
Abstract rule engine interfaces.

Sport-agnostic base classes that all rule engines must implement.
The rule engine receives structured events and produces decisions.
It contains ZERO computer vision code.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class DecisionLabel(str, Enum):
    """Possible decision labels (sport-generic)."""
    IN = "IN"
    OUT = "OUT"
    FAULT = "FAULT"
    LET = "LET"
    ACE = "ACE"
    UNCERTAIN = "UNCERTAIN"


class BoundaryClassification(str, Enum):
    """Detailed boundary classification."""
    CLEARLY_IN = "CLEARLY_IN"
    ON_LINE = "ON_LINE"
    CLEARLY_OUT = "CLEARLY_OUT"
    UNCERTAIN = "UNCERTAIN"


@dataclass
class EventContext:
    """
    Structured event data passed to the rule engine.

    This is the contract between the vision pipeline and the rules.
    Contains NO raw image data — only processed information.
    """
    event_type: str                     # BOUNCE, SERVE, HIT
    court_x: float                      # Court coordinates in meters
    court_y: float
    ball_uncertainty: float = 0.05      # Estimated ball position uncertainty (meters)
    detection_confidence: float = 1.0
    tracking_confidence: float = 1.0
    calibration_confidence: float = 1.0
    event_confidence: float = 1.0
    game_context: str = "RALLY"         # SERVE, RALLY, etc.
    serving_side: Optional[str] = None  # "DEUCE" or "AD"
    server_player: Optional[int] = None # 1 or 2
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RuleDecision:
    """
    The output of a single rule evaluation.

    Every decision includes:
    - What was decided
    - How confident the rule engine is
    - Why the decision was made (explanation)
    - What evidence supports it
    """
    rule_id: str
    decision: DecisionLabel
    classification: BoundaryClassification
    confidence: float
    explanation: str
    evidence: Dict[str, Any] = field(default_factory=dict)


class Rule(ABC):
    """
    Abstract rule interface.

    Each rule implements evaluate() and returns a RuleDecision.
    Rules are deterministic — given the same EventContext,
    they always produce the same RuleDecision.
    """

    @property
    @abstractmethod
    def rule_id(self) -> str:
        """Unique identifier for this rule."""
        ...

    @property
    @abstractmethod
    def sport(self) -> str:
        """Sport this rule belongs to."""
        ...

    @abstractmethod
    def applies_to(self, event: EventContext) -> bool:
        """Check if this rule applies to the given event."""
        ...

    @abstractmethod
    def evaluate(self, event: EventContext) -> RuleDecision:
        """
        Evaluate the rule against the event context.

        Returns a RuleDecision with decision, confidence, and explanation.
        Must NEVER raise an exception — return UNCERTAIN if unable to decide.
        """
        ...


class RuleEngine(ABC):
    """
    Abstract rule engine that orchestrates multiple rules.

    Each sport provides its own RuleEngine implementation
    containing sport-specific rules.
    """

    @abstractmethod
    def evaluate(self, event: EventContext) -> List[RuleDecision]:
        """
        Evaluate all applicable rules against the event.

        Returns a list of RuleDecisions from all matching rules.
        """
        ...

    @abstractmethod
    def get_primary_decision(self, event: EventContext) -> RuleDecision:
        """
        Get the single most relevant decision for the event.

        If multiple rules apply, this selects the most appropriate one.
        """
        ...
