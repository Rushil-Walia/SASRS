"""
SQLAlchemy database engine and session management.

Uses SQLite for MVP development. The SQLAlchemy ORM layer ensures
a painless migration to PostgreSQL for production by simply changing
the DATABASE_URL.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from typing import Generator

from backend.app.config import settings


# For SQLite, we need check_same_thread=False to allow FastAPI's
# async endpoint handlers to use the session across threads.
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=settings.debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session.

    Usage:
        @app.get("/items")
        def read_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all database tables. Called once at application startup."""
    Base.metadata.create_all(bind=engine)
