"""
Abstract base classes for the vision layer.

All detectors and trackers implement these interfaces,
ensuring sport-agnostic extensibility.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum


# =============================================================================
# Detection Data Structures
# =============================================================================

@dataclass
class BoundingBox:
    """Axis-aligned bounding box in image coordinates (pixels)."""
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def foot_position(self) -> Tuple[float, float]:
        """Bottom-center of the bounding box — useful for player ground position."""
        return ((self.x1 + self.x2) / 2, self.y2)


@dataclass
class DetectionResult:
    """A single object detection in one frame."""
    bbox: BoundingBox
    confidence: float
    class_name: str
    frame_id: int
    timestamp: float  # seconds from video start
    track_id: Optional[int] = None  # YOLO's built-in tracking ID, if available


# =============================================================================
# Tracking Data Structures
# =============================================================================

@dataclass
class TrackPoint:
    """A single point in a tracked object's trajectory."""
    frame_id: int
    timestamp: float
    x: float  # image x
    y: float  # image y
    confidence: float
    is_interpolated: bool = False  # True if this point was filled by interpolation

    @property
    def position(self) -> Tuple[float, float]:
        return (self.x, self.y)


@dataclass
class Track:
    """A tracked object across multiple frames."""
    track_id: str
    object_type: str  # "BALL", "PLAYER"
    points: List[TrackPoint] = field(default_factory=list)

    @property
    def latest_point(self) -> Optional[TrackPoint]:
        return self.points[-1] if self.points else None

    @property
    def tracking_confidence(self) -> float:
        """
        Overall tracking confidence based on the ratio of
        real detections vs. interpolated points.
        """
        if not self.points:
            return 0.0
        real_points = [p for p in self.points if not p.is_interpolated]
        if not real_points:
            return 0.0
        # Combine ratio of real detections with average detection confidence
        ratio = len(real_points) / len(self.points)
        avg_conf = sum(p.confidence for p in real_points) / len(real_points)
        return ratio * avg_conf


# =============================================================================
# Abstract Interfaces
# =============================================================================

class BaseDetector(ABC):
    """
    Abstract detector interface.

    Implementations wrap specific models (YOLO, custom CNN, etc.)
    and return structured DetectionResult objects.
    """

    @abstractmethod
    def detect(
        self, frame, frame_id: int, timestamp: float
    ) -> List[DetectionResult]:
        """
        Detect objects in a single frame.

        Args:
            frame: OpenCV BGR image (numpy ndarray)
            frame_id: Sequential frame number
            timestamp: Time in seconds from video start

        Returns:
            List of detections. Empty list if nothing found.
            NEVER fabricate detections.
        """
        ...

    @abstractmethod
    def load_model(self, model_path: str) -> None:
        """Load model weights from the given path."""
        ...


class BaseTracker(ABC):
    """
    Abstract tracker interface.

    Trackers consume per-frame detections and maintain
    temporal state to produce smooth trajectories.
    """

    @abstractmethod
    def update(
        self, detections: List[DetectionResult], frame_id: int, timestamp: float
    ) -> List[Track]:
        """
        Update tracker state with new detections.

        Args:
            detections: Detections from the current frame
            frame_id: Sequential frame number
            timestamp: Time in seconds

        Returns:
            List of active tracks
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """Reset tracker state for a new video."""
        ...
