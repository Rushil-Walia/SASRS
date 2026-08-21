"""
Video processing pipeline — the core orchestrator.

Connects: Video → Vision Pipeline → Events → Rule Engine → Decisions

This service orchestrates the entire processing flow:
1. Read video frames
2. Detect court keypoints → calibrate homography
3. Detect ball per-frame → track → trajectory
4. Detect players per-frame → track
5. Detect bounce events
6. Map events to court coordinates
7. Run rule engine on each event
8. Generate decisions with multi-level confidence
9. Save results to database
10. Emit WebSocket notifications
"""

import time
from typing import List, Optional, Callable
from pathlib import Path

import cv2
import numpy as np
from tqdm import tqdm

from backend.app.config import settings
from backend.app.core.logging import get_logger
from backend.app.schemas.confidence import ConfidenceReport

from backend.vision.detection.ball_detector import BallDetector
from backend.vision.detection.player_detector import PlayerDetector
from backend.vision.tracking.ball_tracker import BallTracker
from backend.vision.tracking.player_tracker import PlayerTracker
from backend.vision.court.keypoint_detector import CourtKeypointDetector
from backend.vision.court.court_calibrator import CourtCalibrator, CalibrationResult
from backend.vision.trajectory.ball_trajectory import BallTrajectoryAnalyzer
from backend.vision.events.bounce_detector import BounceDetector
from backend.vision.events.event_types import VisionEvent, EventType

from backend.rules.base import EventContext, RuleDecision
from backend.rules.tennis.engine import TennisRuleEngine

logger = get_logger("sasrs.pipeline")


class PipelineResult:
    """Container for the complete pipeline output."""

    def __init__(self):
        self.events: List[VisionEvent] = []
        self.decisions: List[dict] = []  # Each contains RuleDecision + ConfidenceReport
        self.calibration: Optional[CalibrationResult] = None
        self.processing_fps: float = 0.0
        self.total_frames: int = 0
        self.video_fps: float = 0.0


class ProcessingPipeline:
    """
    Main processing pipeline for tennis video analysis.

    Orchestrates all vision components and the rule engine
    into a single end-to-end flow.
    """

    def __init__(self):
        # Vision components
        self.ball_detector = BallDetector()
        self.player_detector = PlayerDetector()
        self.ball_tracker = BallTracker()
        self.player_tracker = PlayerTracker()
        self.court_detector = CourtKeypointDetector()
        self.court_calibrator = CourtCalibrator()
        self.trajectory_analyzer = BallTrajectoryAnalyzer()
        self.bounce_detector = BounceDetector()

        # Rule engine
        self.rule_engine = TennisRuleEngine()

        # Callback for progress updates (WebSocket, etc.)
        self._progress_callback: Optional[Callable] = None

    def initialize_models(self) -> None:
        """Load all ML models."""
        logger.info("Loading ML models...")

        self.ball_detector.load_model(settings.ball_detection_model)
        self.player_detector.load_model(settings.player_detection_model)
        self.court_detector.load_model(settings.court_keypoint_model)

        logger.info("All models loaded successfully")

    def set_progress_callback(self, callback: Callable) -> None:
        """Set a callback for progress updates."""
        self._progress_callback = callback

    def process_video(self, video_path: str | Path) -> PipelineResult:
        """
        Process a complete tennis video through the full pipeline.

        Args:
            video_path: Path to the input video file

        Returns:
            PipelineResult with all events, decisions, and metadata
        """
        result = PipelineResult()
        start_time = time.time()

        video_path = Path(video_path)
        logger.info("=" * 60)
        logger.info("Video processing started: %s", video_path.name)
        logger.info("=" * 60)

        # --- Step 1: Read video ---
        logger.info("Step 1: Reading video frames...")
        frames, fps = self._read_video(str(video_path))
        result.total_frames = len(frames)
        result.video_fps = fps
        logger.info("Video loaded: %d frames @ %.1f fps", len(frames), fps)

        if not frames:
            logger.error("No frames could be read from video")
            return result

        # --- Step 2: Court detection and calibration ---
        logger.info("Step 2: Detecting court and computing calibration...")
        court_keypoints = self.court_detector.predict_multi_frame(frames, max_frames=5)
        calibration = self.court_calibrator.calibrate(court_keypoints)
        result.calibration = calibration

        if not calibration.is_valid:
            logger.error("Court calibration failed — cannot proceed with accurate analysis")
        else:
            logger.info(
                "Court calibration completed: confidence=%.3f, reprojection_error=%.2f",
                calibration.confidence,
                calibration.reprojection_error,
            )

        # --- Step 3: Object detection (ball + players) per frame ---
        logger.info("Step 3: Detecting objects frame by frame...")
        self.ball_tracker.reset()
        self.player_tracker.reset()

        for i in tqdm(range(len(frames)), desc="Detecting objects"):
            frame = frames[i]
            timestamp = i / fps if fps > 0 else 0.0

            # Skip frames if configured
            if settings.frame_skip > 0 and i % (settings.frame_skip + 1) != 0:
                continue

            # Ball detection + tracking
            ball_dets = self.ball_detector.detect(frame, i, timestamp)
            self.ball_tracker.update(ball_dets, i, timestamp)

            # Player detection + tracking
            player_dets = self.player_detector.detect(frame, i, timestamp)
            if court_keypoints is not None:
                player_dets = PlayerDetector.filter_to_players(
                    player_dets, court_keypoints.flat
                )
            self.player_tracker.update(player_dets, i, timestamp)

            # Progress update
            if self._progress_callback and i % 30 == 0:
                self._progress_callback({
                    "stage": "detection",
                    "progress": i / len(frames),
                    "frame": i,
                    "total_frames": len(frames),
                })

        # --- Step 4: Ball trajectory interpolation ---
        logger.info("Step 4: Interpolating ball trajectory...")
        ball_track = self.ball_tracker.interpolate()

        # --- Step 5: Trajectory analysis ---
        logger.info("Step 5: Analyzing ball trajectory...")
        trajectory = self.trajectory_analyzer.analyze(ball_track)

        # --- Step 6: Bounce detection ---
        logger.info("Step 6: Detecting bounce events...")
        bounce_events = self.bounce_detector.detect(trajectory)
        logger.info("Detected %d bounce events", len(bounce_events))

        # --- Step 7: Map events to court coordinates ---
        logger.info("Step 7: Mapping events to court coordinates...")
        if calibration.is_valid:
            for event in bounce_events:
                try:
                    court_x, court_y = self.court_calibrator.image_to_court(
                        event.image_x, event.image_y
                    )
                    event.court_x = court_x
                    event.court_y = court_y
                    event.tracking_confidence = ball_track.tracking_confidence
                except Exception as e:
                    logger.warning(
                        "Failed to map event at frame %d to court coords: %s",
                        event.frame_id, str(e),
                    )

        result.events = bounce_events

        # --- Step 8: Rule engine evaluation ---
        logger.info("Step 8: Evaluating rules...")
        for event in bounce_events:
            if event.court_x is None or event.court_y is None:
                logger.warning(
                    "Skipping rule evaluation for event at frame %d — no court coords",
                    event.frame_id,
                )
                continue

            # Build event context for the rule engine
            event_context = EventContext(
                event_type=event.event_type.value,
                court_x=event.court_x,
                court_y=event.court_y,
                ball_uncertainty=0.05,  # Default uncertainty in meters
                detection_confidence=event.detection_confidence,
                tracking_confidence=event.tracking_confidence,
                calibration_confidence=calibration.confidence,
                event_confidence=event.event_confidence,
                game_context="RALLY",  # Default for MVP
            )

            # Get primary decision
            rule_decision = self.rule_engine.get_primary_decision(event_context)

            # Compute multi-level confidence
            confidence = ConfidenceReport.compute(
                ball_detection=event.detection_confidence,
                tracking=event.tracking_confidence,
                court_calibration=calibration.confidence,
                bounce_detection=event.event_confidence,
                rule_evaluation=rule_decision.confidence,
                high_threshold=settings.high_confidence_threshold,
                medium_threshold=settings.medium_confidence_threshold,
            )

            # Generate evidence frame
            evidence_frame_path = None
            if event.frame_id < len(frames):
                evidence_frame_path = self._generate_evidence_frame(
                    frames[event.frame_id],
                    event,
                    rule_decision,
                    video_path.stem,
                )

            result.decisions.append({
                "event": event,
                "rule_decision": rule_decision,
                "confidence": confidence,
                "evidence_frame_path": evidence_frame_path,
            })

            logger.info(
                "Decision generated: %s (%s) — confidence=%.3f [%s] — %s",
                rule_decision.decision.value,
                rule_decision.classification.value,
                confidence.final,
                confidence.tier.value,
                rule_decision.explanation[:80],
            )

        # --- Done ---
        elapsed = time.time() - start_time
        result.processing_fps = len(frames) / elapsed if elapsed > 0 else 0.0

        logger.info("=" * 60)
        logger.info(
            "Video processing completed in %.1fs (%.1f fps)",
            elapsed,
            result.processing_fps,
        )
        logger.info(
            "Results: %d events, %d decisions",
            len(result.events),
            len(result.decisions),
        )
        logger.info("=" * 60)

        return result

    def _read_video(self, video_path: str) -> tuple[list[np.ndarray], float]:
        """Read all frames from a video file."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error("Cannot open video: %s", video_path)
            return [], 0.0

        fps = cap.get(cv2.CAP_PROP_FPS)
        frames = []
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frames.append(frame)

        cap.release()
        return frames, fps

    def _generate_evidence_frame(
        self,
        frame: np.ndarray,
        event: VisionEvent,
        decision: RuleDecision,
        video_stem: str,
    ) -> Optional[str]:
        """Generate an annotated evidence frame for the decision."""
        try:
            from backend.app.services.storage import storage_service

            annotated = frame.copy()

            # Draw ball position
            cx, cy = int(event.image_x), int(event.image_y)
            color = (0, 255, 0) if decision.decision.value == "IN" else (0, 0, 255)
            cv2.circle(annotated, (cx, cy), 15, color, 3)
            cv2.circle(annotated, (cx, cy), 3, color, -1)

            # Draw decision label
            label = f"{decision.decision.value} ({decision.classification.value})"
            cv2.putText(
                annotated, label,
                (cx + 20, cy - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2,
            )

            # Save
            return storage_service.save_evidence_frame(
                video_stem, event.frame_id, annotated
            )
        except Exception as e:
            logger.warning("Failed to generate evidence frame: %s", str(e))
            return None
