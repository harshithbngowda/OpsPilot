import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Incident(Base):
    """Persistent record of a reported infrastructure incident and its evidence."""

    __tablename__ = "incidents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="open")
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")
    target_service: Mapped[str | None] = mapped_column(String(128), nullable=True)
    thread_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    # Explicit evidence distinction (Rule D / AGENTS.md)
    observations: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    hypotheses: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    confirmed_diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_action: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    executed_action: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    verified_outcome: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    tool_executions = relationship(
        "ToolExecution",
        back_populates="incident",
        cascade="all, delete-orphan",
    )
