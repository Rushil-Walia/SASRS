"""
Player detector and identity filter.

Wraps YOLOv8 person detection with YOLO's built-in tracking.
Includes court-proximity filtering to isolate the two players
from spectators, ball boys, and other people.
"""

from typing import List, Dict, Tuple
from pathlib import Path

import numpy as np
from ultralytics import YOLO

from backend.vision.base import BaseDetector, DetectionResult, BoundingBox
from backend.app.core.logging import get_logger
from backend.app.config import settings

logger = get_logger("sasrs.vision.detection")


class PlayerDetector(BaseDetector):
    """
    Player detector using YOLOv8 with built-in tracking.

    Detects all persons in the frame, then filters to the two
    players closest to court keypoints.
    """

    def __init__(self, model_path: str | None = None):
        self.model: YOLO | None = None
        self.confidence_threshold = settings.player_detection_confidence
        if model_path:
            self.load_model(model_path)

    def load_model(self, model_path: str) -> None:
        """Load the YOLO player detection model."""
        path = Path(model_path)
        if not path.is_absolute():
            path = settings.model_dir / path
        logger.info("Loading player detection model: %s", path)
        self.model = YOLO(str(path))
        logger.info("Player detection model loaded successfully")

    def detect(
        self, frame: np.ndarray, frame_id: int, timestamp: float
    ) -> List[DetectionResult]:
        """
        Detect persons in a single frame using YOLO tracking.

        Returns DetectionResult list for all detected persons.
        Use filter_players() afterward to isolate the two players.
        """
        if self.model is None:
            raise RuntimeError("Player detection model not loaded.")

        results = self.model.track(
            frame,
            persist=True,
            conf=self.confidence_threshold,
            verbose=False,
        )[0]

        id_name_dict = results.names
        detections: List[DetectionResult] = []

        for box in results.boxes:
            # Get class name
            cls_id = int(box.cls.tolist()[0])
            cls_name = id_name_dict.get(cls_id, "unknown")

            if cls_name != "person":
                continue

            coords = box.xyxy.tolist()[0]
            conf = float(box.conf.tolist()[0])

            # Get track ID if available
            track_id = None
            if box.id is not None:
                track_id = int(box.id.tolist()[0])

            detections.append(
                DetectionResult(
                    bbox=BoundingBox(
                        x1=coords[0],
                        y1=coords[1],
                        x2=coords[2],
                        y2=coords[3],
                    ),
                    confidence=conf,
                    class_name="PLAYER",
                    frame_id=frame_id,
                    timestamp=timestamp,
                    track_id=track_id,
                )
            )

        if detections:
            logger.debug(
                "Frame %d: Detected %d person(s)",
                frame_id,
                len(detections),
            )

        return detections

    @staticmethod
    def filter_to_players(
        detections: List[DetectionResult],
        court_keypoints: np.ndarray,
    ) -> List[DetectionResult]:
        """
        Filter detections to the two persons closest to the court.

        Uses court keypoint proximity: the two persons whose foot positions
        are nearest to any court keypoint are identified as the players.

        Args:
            detections: All person detections in the frame
            court_keypoints: Flat array of [x0, y0, x1, y1, ...] court keypoints

        Returns:
            The two closest detections, or fewer if not enough detected.
        """
        if len(detections) <= 2:
            return detections

        def min_distance_to_court(det: DetectionResult) -> float:
            foot = det.bbox.foot_position
            min_dist = float("inf")
            for i in range(0, len(court_keypoints), 2):
                kp = (court_keypoints[i], court_keypoints[i + 1])
                dist = ((foot[0] - kp[0]) ** 2 + (foot[1] - kp[1]) ** 2) ** 0.5
                min_dist = min(min_dist, dist)
            return min_dist

        # Sort by distance to court — closest first
        sorted_dets = sorted(detections, key=min_distance_to_court)
        chosen = sorted_dets[:2]

        logger.debug(
            "Filtered %d persons down to 2 players (track_ids: %s)",
            len(detections),
            [d.track_id for d in chosen],
        )
        return chosen
