"""
Court keypoint detector.

Wraps the ResNet-18 model trained to predict tennis court keypoints.
Returns typed CourtKeypoints with confidence estimation.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import torch
import torchvision.transforms as transforms
from torchvision import models

from backend.app.core.logging import get_logger
from backend.app.config import settings

logger = get_logger("sasrs.vision.court")


@dataclass
class CourtKeypoints:
    """
    Detected court keypoints from the CNN model.

    The model predicts 8 keypoints (16 values: x0,y0,x1,y1,...,x7,y7)
    in image pixel coordinates.
    """
    points: np.ndarray  # Shape: (8, 2) — each row is (x, y)
    raw_output: np.ndarray  # Raw flat array from model
    image_width: int
    image_height: int
    confidence: float  # Estimation of prediction quality

    @property
    def flat(self) -> np.ndarray:
        """Flat array [x0, y0, x1, y1, ..., x7, y7]."""
        return self.points.flatten()

    def get_point(self, index: int) -> tuple[float, float]:
        """Get a specific keypoint by index."""
        return (float(self.points[index, 0]), float(self.points[index, 1]))


class CourtKeypointDetector:
    """
    Tennis court keypoint detector using a fine-tuned ResNet-18.

    Predicts 8 court keypoints (corners and line intersections)
    from a single video frame.
    """

    def __init__(self, model_path: str | None = None):
        self.model: Optional[torch.nn.Module] = None
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])
        if model_path:
            self.load_model(model_path)

    def load_model(self, model_path: str) -> None:
        """Load the court keypoint model."""
        path = Path(model_path)
        if not path.is_absolute():
            path = settings.model_dir / path

        logger.info("Loading court keypoint model: %s", path)

        # Build the same architecture as the training script
        model = models.resnet18(pretrained=False)
        model.fc = torch.nn.Linear(model.fc.in_features, 16)  # 8 keypoints * 2

        # Load weights, handling the 'backbone.' prefix from training
        state_dict = torch.load(str(path), map_location="cpu")
        cleaned_state_dict = {}
        for k, v in state_dict.items():
            cleaned_state_dict[k.replace("backbone.", "")] = v
        model.load_state_dict(cleaned_state_dict)

        model.eval()
        self.model = model
        logger.info("Court keypoint model loaded successfully")

    def predict(self, frame: np.ndarray) -> CourtKeypoints:
        """
        Predict court keypoints from a video frame.

        Args:
            frame: OpenCV BGR image

        Returns:
            CourtKeypoints with 8 keypoints in pixel coordinates
        """
        if self.model is None:
            raise RuntimeError("Court keypoint model not loaded.")

        h, w = frame.shape[:2]

        # Preprocess
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image_tensor = self.transform(image_rgb).unsqueeze(0)

        # Inference
        with torch.no_grad():
            outputs = self.model(image_tensor)

        keypoints_raw = outputs.squeeze().cpu().numpy()  # 16 values

        # Scale from 224x224 back to original resolution
        keypoints_scaled = keypoints_raw.copy()
        keypoints_scaled[0::2] *= w / 224.0
        keypoints_scaled[1::2] *= h / 224.0

        # Reshape to (8, 2)
        points = keypoints_scaled.reshape(8, 2)

        # Estimate confidence based on point distribution sanity
        confidence = self._estimate_confidence(points, w, h)

        result = CourtKeypoints(
            points=points,
            raw_output=keypoints_raw,
            image_width=w,
            image_height=h,
            confidence=confidence,
        )

        logger.info(
            "Court keypoints detected: %d points, confidence=%.3f",
            len(points),
            confidence,
        )

        return result

    def predict_multi_frame(
        self, frames: list[np.ndarray], max_frames: int = 5
    ) -> CourtKeypoints:
        """
        Predict court keypoints by averaging predictions across multiple frames.

        This reduces noise and improves calibration quality.
        """
        sample_frames = frames[:max_frames]
        all_points = []

        for frame in sample_frames:
            kp = self.predict(frame)
            all_points.append(kp.points)

        # Average across frames
        avg_points = np.mean(all_points, axis=0)
        h, w = frames[0].shape[:2]
        confidence = self._estimate_confidence(avg_points, w, h)

        logger.info(
            "Multi-frame court keypoints: averaged %d frames, confidence=%.3f",
            len(sample_frames),
            confidence,
        )

        return CourtKeypoints(
            points=avg_points,
            raw_output=avg_points.flatten(),
            image_width=w,
            image_height=h,
            confidence=confidence,
        )

    @staticmethod
    def _estimate_confidence(points: np.ndarray, img_w: int, img_h: int) -> float:
        """
        Estimate keypoint prediction confidence.

        Heuristics:
        1. All points should be within image bounds
        2. Points should form a reasonable quadrilateral (not degenerate)
        3. Spread should be proportional to image size
        """
        score = 1.0

        # Check bounds: penalize points outside image
        for i in range(len(points)):
            x, y = points[i]
            if x < 0 or x > img_w or y < 0 or y > img_h:
                score *= 0.7

        # Check spread: court should occupy a significant portion of the image
        x_spread = np.ptp(points[:, 0]) / img_w
        y_spread = np.ptp(points[:, 1]) / img_h

        if x_spread < 0.1 or y_spread < 0.1:
            score *= 0.5  # Points too clustered — likely bad prediction
        elif x_spread > 0.95 or y_spread > 0.95:
            score *= 0.8  # Points near edges — suspicious

        # Check that we have reasonable aspect ratio for a tennis court
        if x_spread > 0 and y_spread > 0:
            aspect = x_spread / y_spread
            if aspect < 0.2 or aspect > 5.0:
                score *= 0.6  # Very unlikely court shape

        return max(0.0, min(1.0, score))
