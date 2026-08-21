"""
Decisions API routes.

Provides access to officiating decisions and human review submission.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.api.deps import get_db
from backend.app.schemas.decision import DecisionResponse, DecisionListResponse
from backend.app.schemas.review import ReviewRequest, ReviewResponse
from backend.app.models.decision import Decision
from backend.app.models.review import Review
from backend.app.core.exceptions import VideoNotFoundError, DecisionNotFoundError
from backend.app.services.video_service import VideoService
from backend.app.core.logging import get_logger

logger = get_logger("sasrs.api")

router = APIRouter()


@router.get("/videos/{video_id}/decisions", response_model=DecisionListResponse)
async def get_video_decisions(
    video_id: str,
    confidence_tier: Optional[str] = Query(
        None, description="Filter by tier: HIGH, MEDIUM, LOW"
    ),
    decision: Optional[str] = Query(
        None, description="Filter by decision: IN, OUT, FAULT, UNCERTAIN"
    ),
    db: Session = Depends(get_db),
):
    """
    Get all officiating decisions for a video.

    Optionally filter by confidence tier or decision label.
    """
    try:
        VideoService.get_video(db, video_id)
    except VideoNotFoundError:
        raise HTTPException(status_code=404, detail=f"Video not found: {video_id}")

    query = db.query(Decision).filter(Decision.video_id == video_id)

    if confidence_tier:
        query = query.filter(Decision.confidence_tier == confidence_tier.upper())

    if decision:
        query = query.filter(Decision.decision == decision.upper())

    decisions = query.order_by(Decision.created_at).all()

    return DecisionListResponse(
        decisions=[DecisionResponse.model_validate(d) for d in decisions],
        total=len(decisions),
    )


@router.post("/decisions/{decision_id}/review", response_model=ReviewResponse)
async def submit_review(
    decision_id: str,
    review_request: ReviewRequest,
    db: Session = Depends(get_db),
):
    """
    Submit a human review for an AI-generated decision.

    Actions:
    - CONFIRMED: Human agrees with the AI decision
    - OVERRIDDEN: Human provides a corrected label
    - FLAGGED: Human marks the decision for further investigation
    """
    # Find the decision
    dec = db.query(Decision).filter(Decision.id == decision_id).first()
    if not dec:
        raise HTTPException(
            status_code=404, detail=f"Decision not found: {decision_id}"
        )

    # Create review record
    review = Review(
        decision_id=decision_id,
        reviewer_action=review_request.reviewer_action,
        human_label=review_request.human_label,
        feedback=review_request.feedback,
    )
    db.add(review)

    # Update decision status
    if review_request.reviewer_action == "CONFIRMED":
        dec.status = "CONFIRMED"
    elif review_request.reviewer_action == "OVERRIDDEN":
        dec.status = "OVERRIDDEN"
    elif review_request.reviewer_action == "FLAGGED":
        dec.status = "FLAGGED"

    db.commit()
    db.refresh(review)

    logger.info(
        "Review submitted: decision=%s, action=%s, label=%s",
        decision_id,
        review_request.reviewer_action,
        review_request.human_label,
    )

    return ReviewResponse.model_validate(review)
