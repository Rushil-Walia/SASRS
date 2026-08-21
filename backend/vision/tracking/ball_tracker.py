"""
Ball tracker with temporal interpolation and confidence tracking.

Consumes per-frame DetectionResult objects from the BallDetector
and maintains a continuous trajectory with explicit uncertainty.
"""

from typing import List, Optional
from collections import deque

import numpy as np
import pandas as pd

from backend.vision.base import BaseTracker, DetectionResult, Track, TrackPoint
from backend.app.core.logging import get_logger
from backend.app.config import settings

logger = get_logger("sasrs.vision.tracking")


class BallTracker(BaseTracker):
    """
    Tennis ball tracker with temporal interpolation.

    Handles:
    - Continuous trajectory from per-frame detections
    - Short-term interpolation for missing detections
    - Tracking confidence based on detection continuity
    - Explicit marking of interpolated positions
    """

    def __init__(self, max_gap: int | None = None):
        self.max_gap = max_gap or settings.max_interpolation_gap
        self.track = Track(track_id="ball_1", object_type="BALL")
        self._consecutive_misses: int = 0
        self._all_detections: List[Optional[DetectionResult]] = []
        self._frame_ids: List[int] = []
        self._timestamps: List[float] = []

    def update(
        self, detections: List[DetectionResult], frame_id: int, timestamp: float
    ) -> List[Track]:
        """
        Update tracker with new frame detections.

        Takes the highest-confidence ball detection (if any)
        and appends to the trajectory.
        """
        self._frame_ids.append(frame_id)
        self._timestamps.append(timestamp)

        if detections:
            # Take the best detection
            best = detections[0]
            cx, cy = best.bbox.center
            self.track.points.append(
                TrackPoint(
                    frame_id=frame_id,
                    timestamp=timestamp,
                    x=cx,
                    y=cy,
                    confidence=best.confidence,
                    is_interpolated=False,
                )
            )
            self._all_detections.append(best)
            self._consecutive_misses = 0
        else:
            # No detection — record as None for later interpolation
            self._all_detections.append(None)
            self._consecutive_misses += 1

            if self._consecutive_misses > self.max_gap:
                logger.warning(
                    "Ball tracker lost target for %d consecutive frames at frame %d",
                    self._consecutive_misses,
                    frame_id,
                )

        return [self.track]

    def interpolate(self) -> Track:
        """
        Perform full-trajectory interpolation after all frames are processed.

        Uses pandas interpolation (linear) to fill short gaps.
        Marks interpolated points with is_interpolated=True.

        Returns:
            The complete interpolated track
        """
        if not self._all_detections:
            return self.track

        # Build arrays of x, y positions (NaN for missing)
        xs = []
        ys = []
        confs = []
        for det in self._all_detections:
            if det is not None:
                cx, cy = det.bbox.center
                xs.append(cx)
                ys.append(cy)
                confs.append(det.confidence)
            else:
                xs.append(np.nan)
                ys.append(np.nan)
                confs.append(np.nan)

        df = pd.DataFrame({
            "x": xs,
            "y": ys,
            "confidence": confs,
            "frame_id": self._frame_ids,
            "timestamp": self._timestamps,
        })

        # Track which rows had real detections
        is_real = df["x"].notna().tolist()

        # Interpolate missing positions (linear)
        df["x"] = df["x"].interpolate(method="linear", limit=self.max_gap)
        df["y"] = df["y"].interpolate(method="linear", limit=self.max_gap)
        df["confidence"] = df["confidence"].interpolate(method="linear", limit=self.max_gap)

        # Backfill remaining NaNs at the start
        df = df.bfill()

        # Rebuild the track with interpolation flags
        self.track.points.clear()
        for idx, row in df.iterrows():
            if pd.isna(row["x"]) or pd.isna(row["y"]):
                continue  # Still NaN after interpolation — skip
            self.track.points.append(
                TrackPoint(
                    frame_id=int(row["frame_id"]),
                    timestamp=float(row["timestamp"]),
                    x=float(row["x"]),
                    y=float(row["y"]),
                    confidence=float(row["confidence"]) if not pd.isna(row["confidence"]) else 0.0,
                    is_interpolated=not is_real[idx],
                )
            )

        real_count = sum(1 for p in self.track.points if not p.is_interpolated)
        interp_count = sum(1 for p in self.track.points if p.is_interpolated)
        logger.info(
            "Ball trajectory interpolated: %d real + %d interpolated = %d total points",
            real_count,
            interp_count,
            len(self.track.points),
        )

        return self.track

    def reset(self) -> None:
        """Reset tracker state for a new video."""
        self.track = Track(track_id="ball_1", object_type="BALL")
        self._consecutive_misses = 0
        self._all_detections.clear()
        self._frame_ids.clear()
        self._timestamps.clear()
