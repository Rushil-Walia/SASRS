"""
Bounce detector using temporal trajectory analysis.

Identifies ball bounce events by detecting sign changes in
the vertical velocity component within a temporal window.

Refactored from the original get_ball_shot_frames() in the prototype,
with added confidence classification and structured output.
"""

from typing import List

import numpy as np

from backend.vision.trajectory.ball_trajectory import TrajectoryPoint
from backend.vision.events.event_types import VisionEvent, EventType, BounceConfidence
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.vision.events")


class BounceDetector:
    """
    Detects ball bounce events from trajectory analysis.

    A bounce is characterized by a sign change in vertical velocity (vy):
    - Ball coming down (vy > 0) → ball going up (vy < 0) = bounce
    - Ball going up (vy < 0) → ball coming down (vy > 0) = hit/peak

    Uses a temporal window around the candidate frame to validate
    that the direction change is sustained (not noise).
    """

    def __init__(
        self,
        min_sustained_frames: int = 5,
        min_velocity_magnitude: float = 1.0,
        temporal_window: int = 10,
    ):
        """
        Args:
            min_sustained_frames: Minimum frames the new direction must
                be sustained to confirm a bounce
            min_velocity_magnitude: Minimum vy magnitude to consider
                a direction change significant
            temporal_window: Number of frames to look ahead for validation
        """
        self.min_sustained_frames = min_sustained_frames
        self.min_velocity_magnitude = min_velocity_magnitude
        self.temporal_window = temporal_window

    def detect(self, trajectory: List[TrajectoryPoint]) -> List[VisionEvent]:
        """
        Detect bounce events from an analyzed ball trajectory.

        Args:
            trajectory: List of TrajectoryPoint from BallTrajectoryAnalyzer

        Returns:
            List of VisionEvent objects of type BOUNCE
        """
        if len(trajectory) < self.temporal_window + 2:
            logger.warning(
                "Trajectory too short for bounce detection: %d points",
                len(trajectory),
            )
            return []

        bounces: List[VisionEvent] = []

        for i in range(1, len(trajectory) - self.temporal_window):
            prev_vy = trajectory[i - 1].vy
            curr_vy = trajectory[i].vy

            # Detect sign change in vertical velocity
            # Bounce: ball descending (vy > 0) then ascending (vy < 0)
            is_bounce = prev_vy > self.min_velocity_magnitude and curr_vy < -self.min_velocity_magnitude

            # Also detect hit events: ball ascending then descending
            is_hit = prev_vy < -self.min_velocity_magnitude and curr_vy > self.min_velocity_magnitude

            if not (is_bounce or is_hit):
                continue

            # Validate: check if the new direction is sustained
            sustained_count = 0
            for j in range(i + 1, min(i + self.temporal_window, len(trajectory))):
                if is_bounce and trajectory[j].vy < 0:
                    sustained_count += 1
                elif is_hit and trajectory[j].vy > 0:
                    sustained_count += 1

            # Classify confidence
            if sustained_count >= self.min_sustained_frames:
                confidence_level = BounceConfidence.CONFIRMED
                event_confidence = 0.9
            elif sustained_count >= self.min_sustained_frames // 2:
                confidence_level = BounceConfidence.PROBABLE
                event_confidence = 0.7
            else:
                confidence_level = BounceConfidence.UNCERTAIN
                event_confidence = 0.4

            # Only report if at least UNCERTAIN level
            point = trajectory[i]
            event = VisionEvent(
                event_type=EventType.BOUNCE if is_bounce else EventType.HIT,
                frame_id=point.frame_id,
                timestamp=point.timestamp,
                image_x=point.x,
                image_y=point.y,
                detection_confidence=point.confidence,
                event_confidence=event_confidence,
                bounce_confidence=confidence_level,
                metadata={
                    "vy_before": float(prev_vy),
                    "vy_after": float(curr_vy),
                    "sustained_frames": sustained_count,
                    "speed_at_contact": float(point.speed),
                },
            )
            bounces.append(event)

            logger.debug(
                "Bounce candidate at frame %d (t=%.2fs): %s, confidence=%.2f, "
                "vy %.1f→%.1f, sustained=%d",
                point.frame_id,
                point.timestamp,
                confidence_level.value,
                event_confidence,
                prev_vy,
                curr_vy,
                sustained_count,
            )

        # Remove duplicate bounces that are too close together
        bounces = self._deduplicate(bounces, min_frame_gap=15)

        logger.info(
            "Bounce detection complete: %d events detected "
            "(CONFIRMED=%d, PROBABLE=%d, UNCERTAIN=%d)",
            len(bounces),
            sum(1 for b in bounces if b.bounce_confidence == BounceConfidence.CONFIRMED),
            sum(1 for b in bounces if b.bounce_confidence == BounceConfidence.PROBABLE),
            sum(1 for b in bounces if b.bounce_confidence == BounceConfidence.UNCERTAIN),
        )

        return bounces

    @staticmethod
    def _deduplicate(
        events: List[VisionEvent], min_frame_gap: int
    ) -> List[VisionEvent]:
        """Remove events that are too close together, keeping the highest confidence."""
        if not events:
            return events

        # Sort by frame_id
        sorted_events = sorted(events, key=lambda e: e.frame_id)
        deduplicated = [sorted_events[0]]

        for event in sorted_events[1:]:
            last = deduplicated[-1]
            if event.frame_id - last.frame_id < min_frame_gap:
                # Keep the one with higher confidence
                if event.event_confidence > last.event_confidence:
                    deduplicated[-1] = event
            else:
                deduplicated.append(event)

        return deduplicated
