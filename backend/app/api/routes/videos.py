"""
Video API routes.

Handles video upload, listing, status checking, and processing triggers.
"""

from typing import List
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db
from backend.app.schemas.video import (
    VideoUploadResponse,
    VideoResponse,
    VideoStatusResponse,
    VideoListResponse,
)
from backend.app.services.video_service import VideoService
from backend.app.core.exceptions import VideoNotFoundError, InvalidVideoError
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.api")

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@router.post("/videos/upload", response_model=VideoUploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload a tennis video for analysis.

    Accepts MP4, AVI, MOV, MKV, and WebM files.
    """
    # Validate file extension
    import os
    ext = os.path.splitext(file.filename or "video.mp4")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {ext}. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Read file content
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    # Upload and create record
    video = VideoService.upload_video(db, content, file.filename or "video.mp4")

    return VideoUploadResponse(
        id=video.id,
        filename=video.filename,
        status=video.status.value,
        message=f"Video '{video.original_filename}' uploaded successfully",
    )


@router.get("/videos", response_model=VideoListResponse)
async def list_videos(db: Session = Depends(get_db)):
    """List all uploaded videos."""
    videos = VideoService.list_videos(db)
    return VideoListResponse(
        videos=[VideoResponse.model_validate(v) for v in videos],
        total=len(videos),
    )


@router.get("/videos/{video_id}", response_model=VideoResponse)
async def get_video(video_id: str, db: Session = Depends(get_db)):
    """Get details of a specific video."""
    try:
        video = VideoService.get_video(db, video_id)
        return VideoResponse.model_validate(video)
    except VideoNotFoundError:
        raise HTTPException(status_code=404, detail=f"Video not found: {video_id}")


@router.post("/videos/{video_id}/process")
async def process_video(
    video_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Start processing a video through the AI pipeline.

    Processing runs in the background. Check status with GET /videos/{id}/status.
    """
    try:
        video = VideoService.get_video(db, video_id)
    except VideoNotFoundError:
        raise HTTPException(status_code=404, detail=f"Video not found: {video_id}")

    if video.status.value == "PROCESSING":
        raise HTTPException(status_code=409, detail="Video is already being processed")

    # For MVP: process synchronously (blocking)
    # In production: use background tasks or Celery
    logger.info("Starting video processing for: %s", video_id)

    try:
        VideoService.process_video(db, video_id)
        return {
            "message": "Video processing completed",
            "video_id": video_id,
            "status": "COMPLETED",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(e)}",
        )


@router.get("/videos/{video_id}/status", response_model=VideoStatusResponse)
async def get_video_status(video_id: str, db: Session = Depends(get_db)):
    """Check the processing status of a video."""
    try:
        video = VideoService.get_video(db, video_id)
    except VideoNotFoundError:
        raise HTTPException(status_code=404, detail=f"Video not found: {video_id}")

    # Count related events and decisions
    from backend.app.models.event import Event
    from backend.app.models.decision import Decision

    event_count = db.query(Event).filter(Event.video_id == video_id).count()
    decision_count = db.query(Decision).filter(Decision.video_id == video_id).count()

    return VideoStatusResponse(
        id=video.id,
        status=video.status.value,
        processing_fps=video.processing_fps,
        calibration_confidence=video.calibration_confidence,
        error_message=video.error_message,
        total_events=event_count,
        total_decisions=decision_count,
    )
