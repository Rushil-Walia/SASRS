"""
Court calibrator using homography transformation.

Replaces the player-height-based scaling from the original prototype
with a proper perspective transform using cv2.findHomography.

This is the single most critical upgrade: it enables accurate
pixel → court-meters coordinate mapping for boundary decisions.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np

from backend.vision.court.keypoint_detector import CourtKeypoints
from backend.vision.court.court_geometry import TennisCourtGeometry, COURT
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.vision.court")


@dataclass
class CalibrationResult:
    """Result of court calibration."""
    homography_matrix: np.ndarray       # 3x3 perspective transform matrix
    inverse_homography: np.ndarray      # 3x3 inverse (court → image)
    confidence: float                   # 0.0–1.0 based on reprojection error
    reprojection_error: float           # Mean pixel error of reprojected points
    keypoint_confidence: float          # From the keypoint detector
    is_valid: bool                      # False if calibration failed


class CourtCalibrator:
    """
    Computes a homography from detected court keypoints to
    real-world court coordinates (meters).

    The homography matrix H transforms:
        [x_court, y_court, 1]^T = H · [x_image, y_image, 1]^T

    This replaces the fragile player-height-based scaling
    with a geometrically correct perspective transformation.
    """

    def __init__(self, court: TennisCourtGeometry | None = None):
        self.court = court or COURT
        self._calibration: Optional[CalibrationResult] = None

        # Mapping from keypoint indices to known court positions (meters).
        # These mappings depend on the keypoint model's output convention.
        # The existing model outputs 8 keypoints — we map them to known
        # court geometry positions.
        #
        # Based on the original mini_court.py conventions:
        # Keypoint 0: top-left doubles corner    → (0.0, 0.0)
        # Keypoint 1: top-right doubles corner   → (10.97, 0.0)
        # Keypoint 2: bottom-left doubles corner → (0.0, 23.77)
        # Keypoint 3: bottom-right doubles corner→ (10.97, 23.77)
        # Keypoint 4: top-left singles corner    → (1.37, 0.0)
        # Keypoint 5: bottom-left singles corner → (1.37, 23.77)
        # Keypoint 6: top-right singles corner   → (9.60, 0.0)
        # Keypoint 7: bottom-right singles corner→ (9.60, 23.77)
        self._keypoint_to_court = {
            0: (0.0, 0.0),
            1: (self.court.DOUBLES_WIDTH, 0.0),
            2: (0.0, self.court.FULL_LENGTH),
            3: (self.court.DOUBLES_WIDTH, self.court.FULL_LENGTH),
            4: (self.court.DOUBLES_ALLEY, 0.0),
            5: (self.court.DOUBLES_ALLEY, self.court.FULL_LENGTH),
            6: (self.court.DOUBLES_ALLEY + self.court.SINGLES_WIDTH, 0.0),
            7: (self.court.DOUBLES_ALLEY + self.court.SINGLES_WIDTH, self.court.FULL_LENGTH),
        }

    def calibrate(self, keypoints: CourtKeypoints) -> CalibrationResult:
        """
        Compute homography from detected keypoints.

        Uses cv2.findHomography with RANSAC to be robust against
        one or two bad keypoint predictions.

        Args:
            keypoints: Detected court keypoints from CourtKeypointDetector

        Returns:
            CalibrationResult with the homography matrix and confidence
        """
        # Build corresponding point arrays
        image_points = []
        court_points = []

        for idx, court_pos in self._keypoint_to_court.items():
            if idx < len(keypoints.points):
                img_pt = keypoints.points[idx]
                image_points.append(img_pt)
                court_points.append(court_pos)

        if len(image_points) < 4:
            logger.error("Not enough keypoints for homography: %d", len(image_points))
            return CalibrationResult(
                homography_matrix=np.eye(3),
                inverse_homography=np.eye(3),
                confidence=0.0,
                reprojection_error=float("inf"),
                keypoint_confidence=keypoints.confidence,
                is_valid=False,
            )

        src = np.array(image_points, dtype=np.float64)
        dst = np.array(court_points, dtype=np.float64)

        # Compute homography using RANSAC
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)

        if H is None:
            logger.error("Homography computation failed")
            return CalibrationResult(
                homography_matrix=np.eye(3),
                inverse_homography=np.eye(3),
                confidence=0.0,
                reprojection_error=float("inf"),
                keypoint_confidence=keypoints.confidence,
                is_valid=False,
            )

        # Compute inverse homography (court → image)
        H_inv = np.linalg.inv(H)

        # Calculate reprojection error
        reprojection_error = self._compute_reprojection_error(src, dst, H)

        # Estimate calibration confidence
        inlier_ratio = mask.sum() / len(mask) if mask is not None else 0.0
        confidence = self._estimate_confidence(
            reprojection_error, inlier_ratio, keypoints.confidence
        )

        self._calibration = CalibrationResult(
            homography_matrix=H,
            inverse_homography=H_inv,
            confidence=confidence,
            reprojection_error=reprojection_error,
            keypoint_confidence=keypoints.confidence,
            is_valid=True,
        )

        logger.info(
            "Court calibration completed: confidence=%.3f, "
            "reprojection_error=%.2f px, inlier_ratio=%.2f",
            confidence,
            reprojection_error,
            inlier_ratio,
        )

        return self._calibration

    def image_to_court(self, x_image: float, y_image: float) -> Tuple[float, float]:
        """
        Transform pixel coordinates to court coordinates (meters).

        Args:
            x_image: X position in pixels
            y_image: Y position in pixels

        Returns:
            (x_court, y_court) in meters from court origin
        """
        if self._calibration is None or not self._calibration.is_valid:
            raise RuntimeError("Court not calibrated. Call calibrate() first.")

        point = np.array([x_image, y_image, 1.0], dtype=np.float64)
        result = self._calibration.homography_matrix @ point
        result /= result[2]  # Normalize homogeneous coordinates

        return (float(result[0]), float(result[1]))

    def court_to_image(self, x_court: float, y_court: float) -> Tuple[float, float]:
        """
        Transform court coordinates (meters) to pixel coordinates.

        Useful for drawing overlays on the video.
        """
        if self._calibration is None or not self._calibration.is_valid:
            raise RuntimeError("Court not calibrated. Call calibrate() first.")

        point = np.array([x_court, y_court, 1.0], dtype=np.float64)
        result = self._calibration.inverse_homography @ point
        result /= result[2]

        return (float(result[0]), float(result[1]))

    @property
    def calibration(self) -> Optional[CalibrationResult]:
        return self._calibration

    @staticmethod
    def _compute_reprojection_error(
        src: np.ndarray, dst: np.ndarray, H: np.ndarray
    ) -> float:
        """Compute mean reprojection error in destination units (meters)."""
        src_h = np.hstack([src, np.ones((len(src), 1))])
        projected = (H @ src_h.T).T
        projected = projected[:, :2] / projected[:, 2:3]
        errors = np.linalg.norm(projected - dst, axis=1)
        return float(np.mean(errors))

    @staticmethod
    def _estimate_confidence(
        reprojection_error: float,
        inlier_ratio: float,
        keypoint_confidence: float,
    ) -> float:
        """
        Estimate overall calibration confidence.

        Factors:
        - Low reprojection error → high confidence
        - High inlier ratio → high confidence
        - High keypoint detection confidence → high confidence
        """
        # Reprojection error scoring (in meters)
        if reprojection_error < 0.1:
            error_score = 1.0
        elif reprojection_error < 0.5:
            error_score = 0.8
        elif reprojection_error < 1.0:
            error_score = 0.6
        elif reprojection_error < 2.0:
            error_score = 0.4
        else:
            error_score = 0.2

        # Combine with weights
        confidence = (
            0.4 * error_score
            + 0.3 * inlier_ratio
            + 0.3 * keypoint_confidence
        )

        return max(0.0, min(1.0, confidence))
