"""Pydantic schemas for Job API request / response serialization."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, HttpUrl


# ── Enums (mirror the SQLAlchemy model enums) ────────────────────────────
class SourceTypeEnum(str, Enum):
    youtube = "youtube"
    upload = "upload"


class JobStatusEnum(str, Enum):
    pending = "pending"
    uploading = "uploading"
    extracting = "extracting"
    transcribing = "transcribing"
    processing = "processing"
    generating_pdf = "generating_pdf"
    completed = "completed"
    failed = "failed"


class ReadingDepthEnum(str, Enum):
    quick_brief = "quick_brief"
    smart_notes = "smart_notes"
    detailed_notes = "detailed_notes"


class SourceLanguageEnum(str, Enum):
    auto = "auto"
    en = "en"
    bn = "bn"


class OutputLanguageEnum(str, Enum):
    same = "same"
    en = "en"
    bn = "bn"


# ── Request schemas ──────────────────────────────────────────────────────
class ProcessingOptions(BaseModel):
    """Optional processing flags submitted with a job."""

    include_timestamps: bool = True
    preserve_examples: bool = True
    extract_definitions: bool = True
    include_takeaways: bool = True


class JobCreate(BaseModel):
    """Payload for creating a new processing job."""

    source_type: SourceTypeEnum
    source_url: Optional[str] = Field(
        None,
        max_length=2048,
        description="YouTube URL (required when source_type is 'youtube').",
    )
    file_path: Optional[str] = Field(
        None,
        description="Server-side path returned by the upload endpoint (required when source_type is 'upload').",
    )
    original_filename: Optional[str] = Field(None, max_length=512)
    reading_depth: ReadingDepthEnum = ReadingDepthEnum.smart_notes
    source_language: SourceLanguageEnum = SourceLanguageEnum.auto
    output_language: OutputLanguageEnum = OutputLanguageEnum.same
    options: ProcessingOptions = Field(default_factory=ProcessingOptions)

    @field_validator("source_url")
    @classmethod
    def validate_youtube_url(cls, v: Optional[str], info) -> Optional[str]:  # noqa: N805
        source_type = info.data.get("source_type")
        if source_type == SourceTypeEnum.youtube:
            if not v:
                raise ValueError("source_url is required for YouTube jobs.")
            lowered = v.lower()
            if not any(
                domain in lowered
                for domain in ("youtube.com", "youtu.be", "youtube-nocookie.com")
            ):
                raise ValueError("source_url must be a valid YouTube URL.")
        return v

    @field_validator("file_path")
    @classmethod
    def validate_upload_path(cls, v: Optional[str], info) -> Optional[str]:  # noqa: N805
        source_type = info.data.get("source_type")
        if source_type == SourceTypeEnum.upload and not v:
            raise ValueError("file_path is required for upload jobs.")
        return v


# ── Response schemas ─────────────────────────────────────────────────────
class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class JobResponse(BaseModel):
    """Full job representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_type: SourceTypeEnum
    source_url: Optional[str] = None
    original_filename: Optional[str] = None
    file_path: Optional[str] = None
    status: JobStatusEnum
    reading_depth: ReadingDepthEnum
    source_language: Optional[str] = None
    output_language: Optional[str] = None
    include_timestamps: bool = True
    preserve_examples: bool = True
    extract_definitions: bool = True
    include_takeaways: bool = True

    title: Optional[str] = None
    duration_seconds: Optional[float] = None
    detected_language: Optional[str] = None

    transcript_text: Optional[str] = None
    transcript_segments: Optional[List[Dict[str, Any]]] = None

    summary_text: Optional[str] = None
    summary_sections: Optional[Dict[str, Any]] = None
    key_takeaways: Optional[List[str]] = None
    topics: Optional[List[str]] = None

    pdf_path: Optional[str] = None
    txt_path: Optional[str] = None
    srt_path: Optional[str] = None

    error_message: Optional[str] = None

    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    token_usage: Optional[Dict[str, Any]] = None

    created_at: datetime
    updated_at: Optional[datetime] = None


class JobStatus(BaseModel):
    """Lightweight status view used for polling."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: JobStatusEnum
    current_stage: Optional[str] = None
    progress_message: Optional[str] = None


class JobListResponse(BaseModel):
    """Paginated list of jobs."""

    jobs: List[JobResponse]
    total: int


class UploadResponse(BaseModel):
    """Response after a successful file upload."""

    file_path: str
    original_filename: str
    size_bytes: int
