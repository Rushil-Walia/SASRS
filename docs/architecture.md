# SASRS — Architecture

## System Overview

SASRS follows a strict **layered architecture** with clear separation between:

1. **Vision Layer** — AI/CV code that detects objects, tracks trajectories, and identifies events
2. **Rule Engine** — Deterministic, sport-specific logic that evaluates events and produces decisions
3. **API Layer** — REST endpoints and WebSocket for frontend communication
4. **Frontend** — React dashboard for visualization and human-in-the-loop review

### Critical Design Principle

> The rule engine NEVER imports from the vision layer. It receives structured
> `EventContext` objects with court coordinates (meters), confidence scores, and
> metadata — nothing about pixels, frames, or models.

This enables:
- Testing rules without any CV dependencies
- Swapping vision models without changing rules
- Adding new sports by implementing new rules without touching CV code

---

## Data Flow

```
Video Upload
    │
    ▼
┌────────────────────┐
│  1. Frame Reader    │
│  (OpenCV)           │
└────────┬───────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌──────────┐ ┌──────────────────┐
│ 2. Court │ │ 3. Ball/Player   │
│ Keypoint │ │    Detection     │
│ (ResNet) │ │    (YOLO)        │
└────┬─────┘ └────────┬─────────┘
     │                │
     ▼                ▼
┌──────────┐ ┌──────────────────┐
│ 4. Homo- │ │ 5. Tracking      │
│  graphy  │ │ (Interpolation)  │
│ Calibr.  │ │                  │
└────┬─────┘ └────────┬─────────┘
     │                │
     │                ▼
     │       ┌──────────────────┐
     │       │ 6. Trajectory    │
     │       │    Analysis      │
     │       └────────┬─────────┘
     │                │
     │                ▼
     │       ┌──────────────────┐
     │       │ 7. Bounce/Event  │
     │       │    Detection     │
     │       └────────┬─────────┘
     │                │
     ▼                ▼
┌─────────────────────────────────┐
│ 8. Coordinate Mapping           │
│    (pixel → court meters)       │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 9. Rule Engine Evaluation       │
│    (EventContext → RuleDecision)│
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 10. Confidence Aggregation      │
│     (Multi-level → Tier)        │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 11. Database Persistence        │
│     + Evidence Frame Generation │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 12. API Response / WebSocket    │
│     Notification                │
└─────────────────────────────────┘
```

---

## Homography Calibration

The **single most critical upgrade** over the original prototype.

### Before (Prototype)
- Used player height to estimate depth/scale
- Hardcoded constants for court dimensions
- Inaccurate position mapping

### After (SASRS)
- ResNet-18 detects 8 court keypoints in pixel coords
- Known court geometry provides corresponding world coords (meters)
- `cv2.findHomography` with RANSAC computes a 3×3 perspective transform
- Any pixel position can be accurately mapped to court meters

### Confidence Estimation
- Reprojection error (how well does the homography fit the keypoints?)
- RANSAC inlier ratio (how many keypoints agree with the model?)
- Keypoint detection confidence (are the CNN predictions sensible?)

---

## Extensibility

### Adding a new sport

1. Create `backend/rules/<sport>/` with sport-specific rules
2. Create a `<Sport>RuleEngine` implementing the `RuleEngine` base class
3. Define court/field geometry in `<sport>/court_geometry.py`
4. Register the rule engine in the processing pipeline
5. No changes needed to the vision layer (ball/player detection is sport-agnostic)

### Adding a new detection model

1. Create a new detector implementing `BaseDetector` or `BaseTracker`
2. Swap it in the `ProcessingPipeline` constructor
3. No changes needed to the rule engine
