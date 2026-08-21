# SASRS — Known Limitations (Phase 1 MVP)

## Camera Assumptions
- **Fixed camera only**: The system assumes a single, fixed camera angle throughout the video. Pan, tilt, and zoom are not supported.
- **Elevated broadcast angle preferred**: Court keypoint detection works best with a standard broadcast angle (elevated behind the baseline). Non-standard angles (side view, ground level) will degrade calibration accuracy.

## Ball Detection
- **Small ball, high speed**: Tennis balls are small and fast — detection will inevitably miss frames. The tracker interpolates up to a configurable gap (default: 5 frames), but longer occlusions will produce gaps.
- **Model dependency**: Ball detection accuracy depends entirely on the quality of the fine-tuned YOLO model. The system ships without pre-trained weights — you must supply your own model.

## Court Calibration
- **8-keypoint model**: The current ResNet-18 model predicts only 8 court keypoints. If fewer than 4 are accurate, the homography will fail or be inaccurate.
- **Single calibration per video**: The calibrator runs once at the start using the first 5 frames. It does not re-calibrate if the camera shifts mid-video.

## Rule Engine
- **Rally context only**: The MVP defaults all events to "RALLY" context. It does not yet track game state (who is serving, deuce/ad side).
- **No score tracking**: The system does not maintain game score.
- **Singles only**: Boundary decisions use the singles court zone by default. Doubles support is implemented in the geometry but not wired to the API.

## Processing
- **Synchronous processing**: Video processing blocks the API thread for MVP. Large videos will cause timeouts. Background task processing (Celery/Redis) is planned for Phase 2.
- **All frames loaded to memory**: The pipeline reads all frames into memory before processing. Videos longer than ~2 minutes at 1080p may exceed available RAM.

## Frontend
- **No real-time streaming**: The frontend only supports uploaded video files, not live camera feeds.
- **Basic WebSocket**: The WebSocket connection manager is functional but doesn't stream real-time processing updates during synchronous processing.

## Infrastructure
- **SQLite only**: The database is SQLite for simplicity. Not suitable for concurrent users — migrate to PostgreSQL for production.
- **No authentication**: The API has no authentication or authorization.
- **No rate limiting**: No protection against abuse or excessive uploads.
