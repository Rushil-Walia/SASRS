"""
Unit tests for the court calibrator.

Tests the homography-based coordinate transformation
with known point correspondences.
"""

import pytest
import numpy as np
from backend.vision.court.court_calibrator import CourtCalibrator, CalibrationResult
from backend.vision.court.keypoint_detector import CourtKeypoints
from backend.vision.court.court_geometry import COURT


class TestCourtCalibrator:
    """Test the homography calibration pipeline."""

    def setup_method(self):
        self.calibrator = CourtCalibrator()

    def _make_keypoints(
        self, image_points: list[tuple[float, float]], img_w: int = 1920, img_h: int = 1080
    ) -> CourtKeypoints:
        """Create a CourtKeypoints object from image point pairs."""
        pts = np.array(image_points, dtype=np.float64)
        return CourtKeypoints(
            points=pts,
            raw_output=pts.flatten(),
            image_width=img_w,
            image_height=img_h,
            confidence=0.9,
        )

    def _get_identity_keypoints(self) -> CourtKeypoints:
        """
        Create keypoints where image coords = court coords (identity homography).
        Not realistic but useful for testing the math.
        """
        # Map: keypoint[i] image coords = keypoint[i] court coords
        # Using the standard mapping from the calibrator
        image_points = [
            (0.0, 0.0),               # kp0 → doubles top-left
            (10.97, 0.0),             # kp1 → doubles top-right
            (0.0, 23.77),             # kp2 → doubles bottom-left
            (10.97, 23.77),           # kp3 → doubles bottom-right
            (1.37, 0.0),              # kp4 → singles top-left
            (1.37, 23.77),            # kp5 → singles bottom-left
            (9.60, 0.0),              # kp6 → singles top-right
            (9.60, 23.77),            # kp7 → singles bottom-right
        ]
        return self._make_keypoints(image_points, img_w=20, img_h=30)

    def test_calibrate_with_identity_mapping(self):
        """With identity-like mapping, homography should transform correctly."""
        keypoints = self._get_identity_keypoints()
        result = self.calibrator.calibrate(keypoints)

        assert result.is_valid
        assert result.confidence > 0.0
        assert result.reprojection_error < 1.0

    def test_image_to_court_roundtrip(self):
        """image → court → image should roundtrip with low error."""
        keypoints = self._get_identity_keypoints()
        self.calibrator.calibrate(keypoints)

        # Test a known point
        court_x, court_y = self.calibrator.image_to_court(5.0, 10.0)
        img_x, img_y = self.calibrator.court_to_image(court_x, court_y)

        assert abs(img_x - 5.0) < 0.1
        assert abs(img_y - 10.0) < 0.1

    def test_calibration_fails_with_too_few_points(self):
        """Calibration with < 4 keypoints should fail gracefully."""
        keypoints = self._make_keypoints([(0, 0), (1, 1), (2, 2)])
        result = self.calibrator.calibrate(keypoints)
        assert not result.is_valid
        assert result.confidence == 0.0

    def test_uncalibrated_raises_error(self):
        """image_to_court before calibration should raise RuntimeError."""
        fresh = CourtCalibrator()
        with pytest.raises(RuntimeError):
            fresh.image_to_court(100, 200)

    def test_realistic_keypoints(self):
        """Test with more realistic image coordinates."""
        # Simulate a 1920x1080 view of a tennis court
        image_points = [
            (320, 100),    # top-left doubles
            (1600, 100),   # top-right doubles
            (100, 980),    # bottom-left doubles
            (1820, 980),   # bottom-right doubles
            (460, 100),    # top-left singles
            (260, 980),    # bottom-left singles
            (1460, 100),   # top-right singles
            (1660, 980),   # bottom-right singles
        ]
        keypoints = self._make_keypoints(image_points, 1920, 1080)
        result = self.calibrator.calibrate(keypoints)

        assert result.is_valid
        assert result.confidence > 0.3  # Should be reasonable


class TestCalibrationConfidence:
    """Test confidence estimation logic."""

    def test_low_reprojection_high_confidence(self):
        """Low reprojection error should yield higher confidence."""
        conf = CourtCalibrator._estimate_confidence(0.05, 1.0, 0.95)
        assert conf > 0.8

    def test_high_reprojection_low_confidence(self):
        """High reprojection error should yield lower confidence."""
        conf = CourtCalibrator._estimate_confidence(3.0, 0.5, 0.5)
        assert conf < 0.5
