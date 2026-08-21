# SASRS — Test Data Setup

## Recommended Datasets

### 1. tenis_backview (Kaggle) — Primary Dataset

**URL**: https://www.kaggle.com/datasets/
**Description**: 10 annotated tennis match videos (1080×1920, 60fps) with:
- Tennis ball position (center point) per frame
- Player positions per frame
- Court line annotations
- CSV format annotations

**Why it's ideal**:
- Fixed, elevated back-view camera angle (exactly what SASRS expects)
- Pre-annotated ball positions for ground-truth validation
- 60fps provides smooth trajectories for bounce detection
- Multiple matches for testing variety

**Setup**:
```bash
# Download from Kaggle
# Place video files in: storage/test_videos/
# Place CSV annotations in: storage/test_annotations/
```

### 2. Roboflow Universe — YOLO Training Data

**URL**: https://universe.roboflow.com/ (search "Tennis Ball Tracking")
**Description**: Community-contributed datasets formatted for YOLO training
**Use for**: Fine-tuning the ball detection model

### 3. Tennis Ball Object Detection (Mendeley)

**URL**: https://data.mendeley.com/
**Description**: 150 high-quality labeled images
**Use for**: Augmenting training data for ball detection

---

## Directory Structure

```
storage/
├── test_videos/           # Downloaded test videos
│   ├── match_01.mp4
│   ├── match_02.mp4
│   └── match_03.mp4
├── test_annotations/      # Ground truth annotations
│   ├── match_01_ball.csv
│   └── match_01_court.csv
└── videos/                # Uploaded videos (runtime)
```

---

## Model Weights

Place trained model weights in:

```
models/
├── yolov8_ball.pt          # Fine-tuned YOLO for tennis ball
├── yolov8x.pt              # Standard YOLOv8 for player detection
└── court_keypoints.pth     # ResNet-18 court keypoint model
```

If you don't have trained models, use the existing models from the
`tennis_analysis/` prototype directory:
- `models/yolo5_last.pt` → Ball detection
- `models/yolov8x.pt` → Player detection
- `models/model_tennis_court_det.pth` → Court keypoints
