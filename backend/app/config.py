"""
SASRS Application Configuration.

Uses Pydantic Settings for environment-variable-driven configuration.
All paths are resolved relative to the project root.
"""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


# Project root: two levels up from this file (backend/app/config.py -> backend/ -> SASRS/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # --- Application ---
    app_name: str = "SASRS — Smart Automated Sports Referee System"
    app_version: str = "0.1.0"
    debug: bool = True

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000

    # --- Database ---
    # SQLite for MVP; swap to postgresql+asyncpg://... for production
    database_url: str = Field(
        default=f"sqlite:///{PROJECT_ROOT / 'storage' / 'sasrs.db'}",
        description="SQLAlchemy database URL",
    )

    # --- Storage ---
    storage_root: Path = Field(
        default=PROJECT_ROOT / "storage",
        description="Root directory for file storage (videos, frames, etc.)",
    )
    video_upload_dir: Path = Field(
        default=PROJECT_ROOT / "storage" / "videos",
        description="Directory for uploaded video files",
    )
    frame_output_dir: Path = Field(
        default=PROJECT_ROOT / "storage" / "frames",
        description="Directory for extracted/annotated frames",
    )

    # --- Models ---
    model_dir: Path = Field(
        default=PROJECT_ROOT / "models",
        description="Directory containing pre-trained model weights",
    )
    court_keypoint_model: str = "keypoints_model.pth"
    ball_detection_model: str = "yolov8n.pt"
    player_detection_model: str = "yolov8x.pt"

    # --- Vision Pipeline ---
    default_confidence_threshold: float = 0.15
    ball_detection_confidence: float = 0.15
    player_detection_confidence: float = 0.25
    frame_skip: int = 0  # 0 = process every frame
    max_interpolation_gap: int = 10  # max consecutive missing frames to interpolate

    # --- Rule Engine ---
    # Confidence tier thresholds
    high_confidence_threshold: float = 0.85
    medium_confidence_threshold: float = 0.65
    # Ball radius in meters (standard tennis ball diameter ~6.7cm, radius ~3.35cm)
    ball_radius_meters: float = 0.0335
    # Additional uncertainty margin in meters for boundary decisions
    boundary_uncertainty_margin: float = 0.02

    # --- Logging ---
    log_level: str = "INFO"
    log_format: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    # --- CORS ---
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = {
        "env_prefix": "SASRS_",
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    def ensure_directories(self) -> None:
        """Create required storage directories if they don't exist."""
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self.video_upload_dir.mkdir(parents=True, exist_ok=True)
        self.frame_output_dir.mkdir(parents=True, exist_ok=True)


# Singleton instance
settings = Settings()
