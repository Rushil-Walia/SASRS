# SASRS — Smart Automated Sports Referee System

AI-driven automated sports officiating platform that analyzes video feeds and generates real-time, explainable officiating decisions.

**Phase 1 MVP: Tennis**

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Frontend   │────▶│   FastAPI    │────▶│   SQLite     │
│  React + TS  │◀────│   Backend    │◀────│   Database   │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                 ┌──────────┴──────────┐
                 │  Processing Pipeline │
                 │                      │
          ┌──────┴──────┐    ┌──────────┴──────┐
          │ Vision Layer│    │   Rule Engine    │
          │  (CV / AI)  │    │ (Deterministic)  │
          └─────────────┘    └─────────────────┘
```

### Key Separation of Concerns

| Layer | Responsibility | Contains CV Code? |
|-------|---------------|:-:|
| **Vision** | Ball/player detection, court calibration, tracking, bounce detection | ✅ |
| **Rule Engine** | IN/OUT boundary calls, serve validation, confidence evaluation | ❌ |
| **API** | REST endpoints, WebSocket, file uploads | ❌ |
| **Frontend** | Dashboard, video player, decision panel, review queue | ❌ |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- (Optional) Docker + Docker Compose

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Run the server
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Docker

```bash
docker-compose up --build
```

- Backend: http://localhost:8000
- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs

---

## 📁 Project Structure

```
SASRS/
├── backend/
│   ├── app/                    # FastAPI application
│   │   ├── api/routes/         # REST + WebSocket endpoints
│   │   ├── core/               # Logging, exceptions
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic validation schemas
│   │   ├── services/           # Business logic + pipeline
│   │   ├── config.py           # Pydantic settings
│   │   └── main.py             # App entry point
│   ├── vision/                 # AI / Computer Vision layer
│   │   ├── detection/          # Ball + player detectors (YOLO)
│   │   ├── tracking/           # Ball + player trackers
│   │   ├── court/              # Court keypoint + homography calibration
│   │   ├── trajectory/         # Ball trajectory analysis
│   │   ├── events/             # Bounce + event detection
│   │   └── base.py             # Abstract interfaces
│   ├── rules/                  # Deterministic rule engine
│   │   ├── tennis/             # Tennis-specific rules
│   │   └── base.py             # Sport-agnostic base classes
│   ├── tests/                  # Unit tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # React + TypeScript dashboard
│   ├── src/
│   │   ├── pages/              # HomePage, AnalysisPage
│   │   ├── services/           # API client
│   │   ├── types/              # TypeScript type definitions
│   │   └── index.css           # Design system
│   └── Dockerfile
├── storage/                    # Video uploads + evidence frames
├── models/                     # ML model weights
├── docker-compose.yml
└── docs/                       # Architecture docs
```

---

## 🎾 Tennis Rules Implemented

| Rule | Description | Decision |
|------|-------------|----------|
| **Boundary** | Ball IN if any part touches the line (ITF) | IN / OUT / UNCERTAIN |
| **Serve** | Must land in diagonal service box | IN / FAULT / UNCERTAIN |
| **Bounce Validation** | Confirms bounce detection confidence | IN / OUT / UNCERTAIN |

### Uncertainty-Aware Decisions

Every decision uses a **contact radius** model:

```
contact_radius = ball_radius + detection_uncertainty + margin
```

This produces 4 classifications:
- **CLEARLY_IN** — ball center + contact radius fully inside court
- **ON_LINE** — ball contact region overlaps a boundary line → IN per ITF rules
- **CLEARLY_OUT** — ball center + contact radius fully outside court
- **UNCERTAIN** — insufficient confidence to decide

---

## 📊 Multi-Level Confidence System

| Component | Weight | Source |
|-----------|--------|--------|
| Ball Detection | 20% | YOLO confidence at event frame |
| Tracking | 15% | Ratio of real vs. interpolated points |
| Court Calibration | 25% | Homography reprojection error |
| Bounce Detection | 15% | Temporal velocity analysis |
| Rule Evaluation | 25% | Distance margin vs. uncertainty |

**Tiers:**
- **HIGH** (≥ 85%) — Auto-issue decision
- **MEDIUM** (65–85%) — Issue with review recommendation
- **LOW** (< 65%) — Inconclusive, require human review

---

## 🧪 Test Datasets

Recommended datasets for testing:

1. **tenis_backview (Kaggle)** — 10 annotated tennis match videos (1080×1920, 60fps) with ball position, player position, and court line CSV annotations
2. **Roboflow Universe** — Community tennis ball tracking datasets formatted for YOLO training
3. **Tennis Ball - Object Detection (Mendeley)** — 150 labeled images

---

## 🧪 Running Tests

```bash
cd backend
python -m pytest tests/ -v
```

---

## 📝 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/videos/upload` | Upload a tennis video |
| GET | `/api/videos` | List all videos |
| GET | `/api/videos/{id}` | Get video details |
| POST | `/api/videos/{id}/process` | Start AI analysis |
| GET | `/api/videos/{id}/status` | Check processing status |
| GET | `/api/videos/{id}/events` | Get detected events |
| GET | `/api/videos/{id}/decisions` | Get officiating decisions |
| POST | `/api/decisions/{id}/review` | Submit human review |
| WS | `/ws/videos/{id}` | Real-time processing updates |

Full interactive docs available at `/docs` (Swagger UI).

---

## 📋 Known Limitations

See [docs/known-limitations.md](docs/known-limitations.md) for details.

---

## 🗺️ Roadmap

- **Phase 1** (Current): Tennis — uploaded video, fixed camera, IN/OUT decisions
- **Phase 2**: Real-time streams, player scoring, shot classification
- **Phase 3**: Multi-sport support (football, basketball, cricket)
