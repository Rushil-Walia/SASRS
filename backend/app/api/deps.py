"""
FastAPI dependency injection utilities.
"""

from sqlalchemy.orm import Session
from backend.app.models.database import get_db


# Re-export for convenient import in route files
__all__ = ["get_db"]
