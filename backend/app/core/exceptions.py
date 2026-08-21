"""
Custom exception hierarchy for SASRS.

Subsystem-specific exceptions allow precise error identification
without silent failures.
"""


class SASRSError(Exception):
    """Base exception for all SASRS errors."""

    def __init__(self, message: str, subsystem: str = "unknown"):
        self.subsystem = subsystem
        super().__init__(f"[{subsystem}] {message}")


# --- Video / Storage Errors ---

class VideoNotFoundError(SASRSError):
    """Raised when a requested video does not exist."""

    def __init__(self, video_id: str):
        super().__init__(f"Video not found: {video_id}", subsystem="storage")
        self.video_id = video_id


class VideoProcessingError(SASRSError):
    """Raised when video processing encounters a fatal error."""

    def __init__(self, video_id: str, detail: str):
        super().__init__(
            f"Processing failed for video {video_id}: {detail}",
            subsystem="pipeline",
        )
        self.video_id = video_id


class InvalidVideoError(SASRSError):
    """Raised when an uploaded file is not a valid video."""

    def __init__(self, filename: str, reason: str):
        super().__init__(
            f"Invalid video file '{filename}': {reason}",
            subsystem="storage",
        )


# --- Vision Errors ---

class ModelLoadError(SASRSError):
    """Raised when a model file cannot be loaded."""

    def __init__(self, model_path: str, detail: str):
        super().__init__(
            f"Failed to load model '{model_path}': {detail}",
            subsystem="vision",
        )


class CalibrationError(SASRSError):
    """Raised when court calibration fails or produces unreliable results."""

    def __init__(self, detail: str, confidence: float = 0.0):
        super().__init__(
            f"Court calibration failed: {detail} (confidence={confidence:.2f})",
            subsystem="vision.court",
        )
        self.confidence = confidence


class TrackingLostError(SASRSError):
    """Raised when a tracker loses its target for too many consecutive frames."""

    def __init__(self, object_type: str, lost_frames: int):
        super().__init__(
            f"{object_type} tracker lost target for {lost_frames} consecutive frames",
            subsystem="vision.tracking",
        )
        self.object_type = object_type
        self.lost_frames = lost_frames


# --- Rule Engine Errors ---

class RuleEvaluationError(SASRSError):
    """Raised when a rule cannot be evaluated due to insufficient data."""

    def __init__(self, rule_id: str, detail: str):
        super().__init__(
            f"Rule '{rule_id}' evaluation failed: {detail}",
            subsystem="rules",
        )
        self.rule_id = rule_id


# --- Decision Errors ---

class DecisionNotFoundError(SASRSError):
    """Raised when a requested decision does not exist."""

    def __init__(self, decision_id: str):
        super().__init__(
            f"Decision not found: {decision_id}",
            subsystem="api",
        )
        self.decision_id = decision_id
