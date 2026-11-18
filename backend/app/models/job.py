"""SQLAlchemy ORM model for processing jobs."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, TypeDecorator, CHAR


from app.core.database import Base


# ── Portable UUID type ───────────────────────────────────────────────────
class GUID(TypeDecorator):
    """Platform-independent GUID type.

    Uses PostgreSQL's native UUID when available, otherwise stores as CHAR(36).
    """

    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):  # type: ignore[override]
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):  # type: ignore[override]
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(value)
        return str(value)

    def process_result_value(self, value, dialect):  # type: ignore[override]
        if value is None:
            return value
        if not isinstance(value, uuid.UUID):
            return uuid.UUID(str(value))
        return value


# ── Enums ────────────────────────────────────────────────────────────────
class SourceType(str, enum.Enum):
    youtube = "youtube"
    upload = "upload"


class JobStatus(str, enum.Enum):
    pending = "pending"
    uploading = "uploading"
    extracting = "extracting"
    transcribing = "transcribing"
    processing = "processing"
    generating_pdf = "generating_pdf"
    completed = "completed"
    failed = "failed"


class ReadingDepth(str, enum.Enum):
    quick_brief = "quick_brief"
    smart_notes = "smart_notes"
    detailed_notes = "detailed_notes"


# ── Model ────────────────────────────────────────────────────────────────
class Job(Base):
    __tablename__ = "jobs"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Source information
    source_type: Mapped[str] = mapped_column(
        Enum(SourceType, name="source_type_enum", native_enum=False),
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(512), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        Enum(JobStatus, name="job_status_enum", native_enum=False),
        nullable=False,
        default=JobStatus.pending,
    )

    # Processing options
    reading_depth: Mapped[str] = mapped_column(
        Enum(ReadingDepth, name="reading_depth_enum", native_enum=False),
        nullable=False,
        default=ReadingDepth.smart_notes,
    )
    source_language: Mapped[str | None] = mapped_column(String(10), nullable=True, default="auto")
    output_language: Mapped[str | None] = mapped_column(String(10), nullable=True, default="same")
    include_timestamps: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preserve_examples: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    extract_definitions: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    include_takeaways: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Content metadata
    title: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    detected_language: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # Transcript
    transcript_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript_segments: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Summary / output
    summary_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_sections: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    key_takeaways: Mapped[list | None] = mapped_column(JSON, nullable=True)
    topics: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Generated files
    pdf_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    txt_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    srt_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Error tracking
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timing
    processing_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Usage
    token_usage: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=True,
    )

    def __repr__(self) -> str:
        return f"<Job {self.id} status={self.status}>"
