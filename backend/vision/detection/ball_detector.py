"""
Tennis ball detector.

Wraps a fine-tuned YOLO model for tennis ball detection.
Returns structured DetectionResult objects with confidence scores.
Does NOT perform tracking — that is the tracker's responsibility.
"""

from typing import List
from pathlib import Path

import numpy as np
from ultralytics import YOLO

from backend.vision.base import BaseDetector, DetectionResult, BoundingBox
from backend.app.core.logging import get_logger
from backend.app.config import settings

logger = get_logger("sasrs.vision.detection")


class BallDetector(BaseDetector):
    """
    Tennis ball detector using a fine-tuned YOLO model.

    The detector handles:
    - Small-object detection
    - Multiple candidate detections (returns highest confidence)
    - Missing detections (returns empty list, never fabricates)
    """

    def __init__(self, model_path: str | None = None):
        self.model: YOLO | None = None
        self.confidence_threshold = settings.ball_detection_confidence
        if model_path:
            self.load_model(model_path)

    def load_model(self, model_path: str) -> None:
        """Load the YOLO ball detection model."""
        path = Path(model_path)
        if not path.is_absolute():
            path = settings.model_dir / path
        logger.info("Loading ball detection model: %s", path)
        self.model = YOLO(str(path))
        logger.info("Ball detection model loaded successfully")

    def detect(
        self, frame: np.ndarray, frame_id: int, timestamp: float
    ) -> List[DetectionResult]:
        """
        Detect tennis ball(s) in a single frame.

        Returns a list of DetectionResult objects sorted by confidence (highest first).
        Returns an empty list if no ball is detected — NEVER fabricates.
        """
        if self.model is None:
            raise RuntimeError("Ball detection model not loaded. Call load_model() first.")

        results = self.model.predict(
            frame,
            conf=self.confidence_threshold,
            verbose=False,
        )[0]

        detections: List[DetectionResult] = []
        for box in results.boxes:
            coords = box.xyxy.tolist()[0]
            conf = float(box.conf.tolist()[0])

            detections.append(
                DetectionResult(
                    bbox=BoundingBox(
                        x1=coords[0],
                        y1=coords[1],
                        x2=coords[2],
                        y2=coords[3],
                    ),
                    confidence=conf,
                    class_name="BALL",
                    frame_id=frame_id,
                    timestamp=timestamp,
                )
            )

        # Sort by confidence descending — the best detection first
        detections.sort(key=lambda d: d.confidence, reverse=True)

        if detections:
            logger.debug(
                "Frame %d: Detected %d ball candidate(s), best confidence=%.3f",
                frame_id,
                len(detections),
                detections[0].confidence,
            )

        return detections
