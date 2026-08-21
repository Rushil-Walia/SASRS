"""
File storage abstraction for SASRS.

Provides a consistent interface for storing and retrieving files
(videos, frames, evidence images). Uses local filesystem for MVP
but designed for easy swap to S3/GCS.
"""

import shutil
import uuid
from pathlib import Path
from typing import Optional, BinaryIO

import cv2
import numpy as np

from backend.app.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.storage")


class StorageService:
    """
    Abstraction over file storage.

    For MVP: local filesystem under storage/.
    For production: swap to S3/GCS by implementing the same interface.
    """

    def __init__(self) -> None:
        settings.ensure_directories()

    def save_uploaded_video(
        self, file_content: bytes, original_filename: str
    ) -> tuple[str, Path]:
        """
        Save an uploaded video file.

        Returns:
            Tuple of (generated_filename, absolute_path)
        """
        ext = Path(original_filename).suffix or ".mp4"
        generated_name = f"{uuid.uuid4().hex}{ext}"
        dest = settings.video_upload_dir / generated_name
        dest.write_bytes(file_content)
        logger.info("Video saved: %s -> %s", original_filename, dest)
        return generated_name, dest

    def get_video_path(self, filename: str) -> Path:
        """Get the full path to a stored video file."""
        return settings.video_upload_dir / filename

    def save_evidence_frame(
        self, video_id: str, frame_id: int, frame: np.ndarray
    ) -> str:
        """
        Save an annotated evidence frame as a JPEG image.

        Returns:
            Relative path to the saved frame (relative to storage root)
        """
        frame_dir = settings.frame_output_dir / video_id
        frame_dir.mkdir(parents=True, exist_ok=True)
        filename = f"evidence_frame_{frame_id}.jpg"
        filepath = frame_dir / filename
        cv2.imwrite(str(filepath), frame)
        logger.info("Evidence frame saved: %s", filepath)
        # Return relative path for storage in database
        return str(filepath.relative_to(settings.storage_root))

    def get_frame_path(self, relative_path: str) -> Path:
        """Get the full path to a stored frame."""
        return settings.storage_root / relative_path

    def get_video_metadata(self, video_path: Path) -> dict:
        """
        Extract video metadata using OpenCV.

        Returns:
            Dict with fps, width, height, total_frames, duration_seconds
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        metadata = {
            "fps": cap.get(cv2.CAP_PROP_FPS),
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        }
        metadata["duration_seconds"] = (
            metadata["total_frames"] / metadata["fps"]
            if metadata["fps"] > 0
            else 0.0
        )
        cap.release()

        logger.info(
            "Video metadata: %dx%d @ %.1f fps, %.1fs duration, %d frames",
            metadata["width"],
            metadata["height"],
            metadata["fps"],
            metadata["duration_seconds"],
            metadata["total_frames"],
        )
        return metadata


# Singleton
storage_service = StorageService()
