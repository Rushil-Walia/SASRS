"""
Ball trajectory analysis.

Analyzes the ball's trajectory to compute velocity, smoothed positions,
and to provide data for bounce detection.
"""

from dataclasses import dataclass, field
from typing import List, Tuple

import numpy as np

from backend.vision.base import Track, TrackPoint
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.vision.trajectory")


@dataclass
class TrajectoryPoint:
    """Enhanced trajectory point with velocity information."""
    frame_id: int
    timestamp: float
    x: float
    y: float
    vx: float = 0.0  # velocity in x (pixels/frame)
    vy: float = 0.0  # velocity in y (pixels/frame)
    speed: float = 0.0  # magnitude of velocity
    is_interpolated: bool = False
    confidence: float = 1.0


class BallTrajectoryAnalyzer:
    """
    Analyzes ball trajectory for velocity, direction changes,
    and smoothed positions.

    Uses a rolling window for smoothing and computes per-frame
    velocity vectors.
    """

    def __init__(self, smoothing_window: int = 5):
        self.smoothing_window = smoothing_window

    def analyze(self, track: Track) -> List[TrajectoryPoint]:
        """
        Analyze the ball track and produce enriched trajectory points
        with velocity information.

        Args:
            track: Ball track from BallTracker

        Returns:
            List of TrajectoryPoint with computed velocities
        """
        if len(track.points) < 2:
            return [
                TrajectoryPoint(
                    frame_id=p.frame_id,
                    timestamp=p.timestamp,
                    x=p.x,
                    y=p.y,
                    confidence=p.confidence,
                    is_interpolated=p.is_interpolated,
                )
                for p in track.points
            ]

        # Extract raw positions
        xs = np.array([p.x for p in track.points], dtype=np.float64)
        ys = np.array([p.y for p in track.points], dtype=np.float64)

        # Smooth positions using rolling mean
        xs_smooth = self._rolling_mean(xs, self.smoothing_window)
        ys_smooth = self._rolling_mean(ys, self.smoothing_window)

        # Compute velocities (pixels/frame)
        vx = np.gradient(xs_smooth)
        vy = np.gradient(ys_smooth)
        speed = np.sqrt(vx ** 2 + vy ** 2)

        trajectory: List[TrajectoryPoint] = []
        for i, point in enumerate(track.points):
            trajectory.append(
                TrajectoryPoint(
                    frame_id=point.frame_id,
                    timestamp=point.timestamp,
                    x=float(xs_smooth[i]),
                    y=float(ys_smooth[i]),
                    vx=float(vx[i]),
                    vy=float(vy[i]),
                    speed=float(speed[i]),
                    is_interpolated=point.is_interpolated,
                    confidence=point.confidence,
                )
            )

        logger.info(
            "Trajectory analyzed: %d points, avg speed=%.1f px/frame",
            len(trajectory),
            float(np.mean(speed)),
        )

        return trajectory

    @staticmethod
    def _rolling_mean(data: np.ndarray, window: int) -> np.ndarray:
        """Compute rolling mean with edge handling."""
        kernel = np.ones(window) / window
        # Use 'same' mode and handle edges with reflection
        padded = np.pad(data, window // 2, mode="reflect")
        smoothed = np.convolve(padded, kernel, mode="valid")
        # Ensure same length as input
        return smoothed[: len(data)]
