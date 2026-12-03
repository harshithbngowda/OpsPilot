from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


settings = get_settings()
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy database session and close it after request completion."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection(db: Session) -> tuple[bool, bool, str]:
    """Verify PostgreSQL connectivity and pgvector extension availability.

    Returns:
        Tuple of (db_ok, pgvector_ok, detail_message).
    """
    try:
        db.execute(text("SELECT 1"))
        row = db.execute(
            text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        ).fetchone()
        pgvector_ok = row is not None
        return True, pgvector_ok, "connected" if pgvector_ok else "connected (vector extension missing)"
    except Exception as exc:
        return False, False, str(exc)
