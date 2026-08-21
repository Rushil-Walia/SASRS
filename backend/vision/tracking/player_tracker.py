"""
Player tracker with persistent identity assignment.

Maintains Player 1 and Player 2 identities across frames
using YOLO's built-in tracking IDs and court-side heuristics.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

import numpy as np

from backend.vision.base import BaseTracker, DetectionResult, Track, TrackPoint
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.vision.tracking")


@dataclass
class PlayerIdentity:
    """Persistent player identity assignment."""
    player_label: int  # 1 or 2
    yolo_track_id: int
    court_side: str  # "NEAR" or "FAR" (relative to camera)


class PlayerTracker(BaseTracker):
    """
    Player tracker that assigns persistent Player 1 / Player 2 identities.

    Uses YOLO's built-in tracking for frame-to-frame association.
    Court side is determined from the vertical position in the image.
    """

    def __init__(self):
        self.tracks: Dict[int, Track] = {}  # player_label -> Track
        self._identity_map: Dict[int, int] = {}  # yolo_track_id -> player_label
        self._initialized = False

    def update(
        self, detections: List[DetectionResult], frame_id: int, timestamp: float
    ) -> List[Track]:
        """
        Update player tracks with new detections.

        On first call, assigns Player 1 (near side / bottom) and
        Player 2 (far side / top) based on vertical position.
        """
        if not detections:
            return list(self.tracks.values())

        if not self._initialized and len(detections) >= 2:
            self._initialize_identities(detections)

        for det in detections:
            if det.track_id is None:
                continue

            player_label = self._identity_map.get(det.track_id)
            if player_label is None:
                # Unknown track ID — try to match to existing player
                player_label = self._match_to_existing(det)
                if player_label is not None:
                    self._identity_map[det.track_id] = player_label

            if player_label is None:
                continue

            if player_label not in self.tracks:
                self.tracks[player_label] = Track(
                    track_id=f"player_{player_label}",
                    object_type="PLAYER",
                )

            cx, cy = det.bbox.center
            self.tracks[player_label].points.append(
                TrackPoint(
                    frame_id=frame_id,
                    timestamp=timestamp,
                    x=cx,
                    y=cy,
                    confidence=det.confidence,
                    is_interpolated=False,
                )
            )

        return list(self.tracks.values())

    def _initialize_identities(self, detections: List[DetectionResult]) -> None:
        """
        Assign initial Player 1 / Player 2 based on vertical position.

        Player at the bottom of the image (larger y) = Player 1 (near side).
        Player at the top of the image (smaller y) = Player 2 (far side).
        """
        # Sort by foot y-position descending (bottom of image first)
        sorted_dets = sorted(
            [d for d in detections if d.track_id is not None],
            key=lambda d: d.bbox.foot_position[1],
            reverse=True,
        )

        if len(sorted_dets) >= 2:
            self._identity_map[sorted_dets[0].track_id] = 1  # Near side
            self._identity_map[sorted_dets[1].track_id] = 2  # Far side
            self._initialized = True
            logger.info(
                "Player identities initialized: Player 1 (track=%d), Player 2 (track=%d)",
                sorted_dets[0].track_id,
                sorted_dets[1].track_id,
            )

    def _match_to_existing(self, det: DetectionResult) -> Optional[int]:
        """
        Try to match a new track ID to an existing player by position proximity.
        """
        if not self.tracks:
            return None

        best_label = None
        best_dist = float("inf")
        cx, cy = det.bbox.center

        for label, track in self.tracks.items():
            if track.latest_point:
                dist = (
                    (cx - track.latest_point.x) ** 2
                    + (cy - track.latest_point.y) ** 2
                ) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_label = label

        # Only match if reasonably close (within 200 pixels)
        if best_dist < 200:
            return best_label
        return None

    def get_player_positions(
        self, frame_id: int
    ) -> Dict[int, Tuple[float, float]]:
        """Get player positions at a specific frame."""
        positions = {}
        for label, track in self.tracks.items():
            for point in track.points:
                if point.frame_id == frame_id:
                    positions[label] = (point.x, point.y)
                    break
        return positions

    def reset(self) -> None:
        """Reset tracker state."""
        self.tracks.clear()
        self._identity_map.clear()
        self._initialized = False
