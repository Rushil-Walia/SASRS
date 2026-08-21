"""
SASRS — Smart Automated Sports Referee System

FastAPI application entry point.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.app.core.logging import setup_logging, get_logger
from backend.app.models.database import init_db

logger = get_logger("sasrs.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # --- Startup ---
    setup_logging(level=settings.log_level)
    logger.info("=" * 60)
    logger.info("SASRS — Smart Automated Sports Referee System")
    logger.info("Version: %s", settings.app_version)
    logger.info("=" * 60)

    # Ensure storage directories exist
    settings.ensure_directories()
    logger.info("Storage root: %s", settings.storage_root)

    # Initialize database tables
    init_db()
    logger.info("Database initialized: %s", settings.database_url)

    logger.info("SASRS is ready.")
    logger.info("=" * 60)

    yield

    # --- Shutdown ---
    logger.info("SASRS shutting down.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "AI-driven automated sports officiating platform. "
        "Analyzes video feeds and generates real-time, explainable officiating decisions."
    ),
    lifespan=lifespan,
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static storage for serving evidence frames
if settings.storage_root.exists():
    app.mount(
        "/storage",
        StaticFiles(directory=str(settings.storage_root)),
        name="storage",
    )


# --- Health Check ---
@app.get("/api/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
    }


# API Routes
from backend.app.api.routes import videos, events, decisions, websocket
app.include_router(videos.router, prefix="/api", tags=["Videos"])
app.include_router(events.router, prefix="/api", tags=["Events"])
app.include_router(decisions.router, prefix="/api", tags=["Decisions"])
app.include_router(websocket.router, tags=["WebSocket"])
