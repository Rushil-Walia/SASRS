"""
Video service — handles video lifecycle (upload, processing, status).

Bridges the API layer with the processing pipeline and database.
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.core.logging import get_logger
from backend.app.core.exceptions import VideoNotFoundError, VideoProcessingError
from backend.app.models.video import Video, VideoStatus
from backend.app.models.event import Event
from backend.app.models.decision import Decision
from backend.app.services.storage import storage_service
from backend.app.services.processing_pipeline import ProcessingPipeline
from backend.app.schemas.confidence import ConfidenceTier

logger = get_logger("sasrs.api")

# Singleton pipeline (models loaded once)
_pipeline: Optional[ProcessingPipeline] = None


def get_pipeline() -> ProcessingPipeline:
    """Get or create the singleton processing pipeline."""
    global _pipeline
    if _pipeline is None:
        _pipeline = ProcessingPipeline()
        _pipeline.initialize_models()
    return _pipeline


class VideoService:
    """Manages video upload, processing, and retrieval."""

    @staticmethod
    def upload_video(
        db: Session, file_content: bytes, original_filename: str
    ) -> Video:
        """
        Upload a video file and create a database record.

        Returns the created Video model.
        """
        # Save file to storage
        stored_name, stored_path = storage_service.save_uploaded_video(
            file_content, original_filename
        )

        # Extract video metadata
        metadata = storage_service.get_video_metadata(stored_path)

        # Create database record
        video = Video(
            filename=stored_name,
            original_filename=original_filename,
            status=VideoStatus.UPLOADED,
            fps=metadata["fps"],
            width=metadata["width"],
            height=metadata["height"],
            duration_seconds=metadata["duration_seconds"],
            total_frames=metadata["total_frames"],
        )
        db.add(video)
        db.commit()
        db.refresh(video)

        logger.info(
            "Video uploaded: %s (id=%s, %dx%d, %.1fs)",
            original_filename,
            video.id,
            video.width,
            video.height,
            video.duration_seconds,
        )

        return video

    @staticmethod
    def get_video(db: Session, video_id: str) -> Video:
        """Get a video by ID, or raise VideoNotFoundError."""
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            raise VideoNotFoundError(video_id)
        return video

    @staticmethod
    def list_videos(db: Session) -> list[Video]:
        """List all videos ordered by creation date."""
        return db.query(Video).order_by(Video.created_at.desc()).all()

    @staticmethod
    def process_video(db: Session, video_id: str) -> Video:
        """
        Process a video through the full AI pipeline.

        This is the main entry point that triggers:
        1. Video reading
        2. Court calibration
        3. Object detection + tracking
        4. Bounce detection
        5. Rule evaluation
        6. Decision generation
        """
        video = VideoService.get_video(db, video_id)

        if video.status == VideoStatus.PROCESSING:
            logger.warning("Video %s is already being processed", video_id)
            return video

        # Update status
        video.status = VideoStatus.PROCESSING
        video.processing_started_at = datetime.now(timezone.utc)
        db.commit()

        try:
            # Get the video file path
            video_path = storage_service.get_video_path(video.filename)

            # Run the processing pipeline
            pipeline = get_pipeline()
            pipeline_result = pipeline.process_video(video_path)

            # Save events to database
            for vision_event in pipeline_result.events:
                event = Event(
                    video_id=video_id,
                    event_type=vision_event.event_type.value,
                    frame_id=vision_event.frame_id,
                    timestamp=vision_event.timestamp,
                    court_x=vision_event.court_x,
                    court_y=vision_event.court_y,
                    image_x=vision_event.image_x,
                    image_y=vision_event.image_y,
                    detection_confidence=vision_event.detection_confidence,
                    tracking_confidence=vision_event.tracking_confidence,
                    event_confidence=vision_event.event_confidence,
                    metadata_json=vision_event.metadata,
                )
                db.add(event)
                db.flush()  # Get the event ID

                # Save decisions linked to this event
                for dec_data in pipeline_result.decisions:
                    if dec_data["event"].frame_id == vision_event.frame_id:
                        rule_dec = dec_data["rule_decision"]
                        confidence = dec_data["confidence"]

                        decision = Decision(
                            video_id=video_id,
                            event_id=event.id,
                            decision=rule_dec.decision.value,
                            classification=rule_dec.classification.value,
                            rule_id=rule_dec.rule_id,
                            explanation=rule_dec.explanation,
                            evidence=rule_dec.evidence,
                            ball_detection_confidence=confidence.ball_detection,
                            tracking_confidence=confidence.tracking,
                            calibration_confidence=confidence.court_calibration,
                            bounce_detection_confidence=confidence.bounce_detection,
                            rule_confidence=confidence.rule_evaluation,
                            final_confidence=confidence.final,
                            confidence_tier=confidence.tier.value,
                            status="AI_GENERATED",
                            evidence_frame_path=dec_data.get("evidence_frame_path"),
                        )
                        db.add(decision)

            # Update video status
            video.status = VideoStatus.COMPLETED
            video.processing_completed_at = datetime.now(timezone.utc)
            video.processing_fps = pipeline_result.processing_fps
            if pipeline_result.calibration:
                video.calibration_confidence = pipeline_result.calibration.confidence

            db.commit()

            logger.info(
                "Video %s processing completed: %d events, %d decisions",
                video_id,
                len(pipeline_result.events),
                len(pipeline_result.decisions),
            )

        except Exception as e:
            video.status = VideoStatus.FAILED
            video.error_message = str(e)[:500]
            db.commit()
            logger.error("Video %s processing failed: %s", video_id, str(e))
            raise VideoProcessingError(video_id, str(e))

        return video
