"""Job CRUD and file-upload endpoints."""

from __future__ import annotations

import json
import logging
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select, func as sa_func, delete
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.database import get_db
from app.core.redis import JOB_QUEUE_KEY, get_redis
from app.models.job import Job, JobStatus as JobStatusEnum, SourceType, ReadingDepth
from app.schemas.job import (
    JobCreate,
    JobListResponse,
    JobResponse,
    JobStatus,
    UploadResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# ── Allowed upload extensions & MIME types ────────────────────────────────
ALLOWED_EXTENSIONS = {".mp4", ".mp3", ".wav", ".webm", ".m4a", ".ogg", ".flac"}
ALLOWED_CONTENT_TYPES = {
    "video/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/webm",
    "video/webm",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
    "audio/ogg",
    "audio/flac",
}

# Kept as an alias for the shared queue key defined in app.core.redis.
REDIS_JOB_QUEUE = JOB_QUEUE_KEY


# ── Helpers ──────────────────────────────────────────────────────────────
def _validate_file_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return ext


async def _get_job_or_404(job_id: uuid.UUID, db: AsyncSession) -> Job:
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found.",
        )
    return job


async def _enqueue_job(redis: aioredis.Redis, job_id: uuid.UUID) -> None:
    """Push a job ID onto the Redis processing queue."""
    payload = json.dumps({"job_id": str(job_id), "enqueued_at": datetime.now(timezone.utc).isoformat()})
    await redis.rpush(REDIS_JOB_QUEUE, payload)
    logger.info("Enqueued job %s", job_id)


# ── POST /api/uploads — file upload ─────────────────────────────────────
@router.post("/uploads", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(...)) -> UploadResponse:
    """Accept an audio/video file upload; persist it and return its server path."""

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    _validate_file_extension(file.filename)

    # Validate content type (lenient — also accept application/octet-stream)
    if file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES and file.content_type != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{file.content_type}'.",
        )

    # Generate a unique filename to avoid collisions
    ext = Path(file.filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = Path(settings.UPLOAD_DIR) / unique_name
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Stream to disk and enforce size limit
    total_bytes = 0
    max_bytes = settings.max_upload_size_bytes

    async with aiofiles.open(dest, "wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)  # 1 MiB chunks
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > max_bytes:
                await out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
                )
            await out.write(chunk)

    logger.info("Uploaded %s (%d bytes) → %s", file.filename, total_bytes, dest)

    return UploadResponse(
        file_path=str(dest),
        original_filename=file.filename,
        size_bytes=total_bytes,
    )


# ── POST /api/jobs — create job ─────────────────────────────────────────
@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobCreate,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> JobResponse:
    """Create a new processing job and enqueue it."""

    # For upload jobs, verify the referenced file actually exists
    if payload.source_type == "upload":
        if not payload.file_path or not Path(payload.file_path).is_file():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file not found at the given file_path. Upload the file first via POST /api/uploads.",
            )

    job = Job(
        source_type=payload.source_type,
        source_url=payload.source_url,
        file_path=payload.file_path,
        original_filename=payload.original_filename,
        status=JobStatusEnum.pending,
        reading_depth=payload.reading_depth,
        source_language=payload.source_language,
        output_language=payload.output_language,
        include_timestamps=payload.options.include_timestamps,
        preserve_examples=payload.options.preserve_examples,
        extract_definitions=payload.options.extract_definitions,
        include_takeaways=payload.options.include_takeaways,
    )

    db.add(job)
    await db.flush()
    await db.refresh(job)

    # Enqueue for async processing
    await _enqueue_job(redis, job.id)

    logger.info("Created job %s (type=%s)", job.id, job.source_type)
    return JobResponse.model_validate(job)


# ── GET /api/jobs — list recent jobs ─────────────────────────────────────
@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    """Return a paginated list of jobs, most recent first."""

    query = select(Job)
    count_query = select(sa_func.count(Job.id))

    if status_filter:
        query = query.where(Job.status == status_filter)
        count_query = count_query.where(Job.status == status_filter)

    query = query.order_by(Job.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    jobs = result.scalars().all()

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=total,
    )


# ── GET /api/jobs/{id} — job details ────────────────────────────────────
@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """Return full details for a single job."""
    job = await _get_job_or_404(job_id, db)
    return JobResponse.model_validate(job)


# ── POST /api/jobs/{id}/retry — retry failed job ────────────────────────
@router.post("/jobs/{job_id}/retry", response_model=JobResponse)
async def retry_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> JobResponse:
    """Reset a failed job and re-enqueue it for processing."""
    job = await _get_job_or_404(job_id, db)

    if job.status != JobStatusEnum.failed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only failed jobs can be retried. Current status: {job.status}",
        )

    job.status = JobStatusEnum.pending
    job.error_message = None
    job.processing_started_at = None
    job.processing_completed_at = None
    await db.flush()
    await db.refresh(job)

    await _enqueue_job(redis, job.id)
    logger.info("Retrying job %s", job.id)

    return JobResponse.model_validate(job)


# ── GET /api/jobs/{id}/transcript — transcript ──────────────────────────
@router.get("/jobs/{job_id}/transcript")
async def get_transcript(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Return the transcript text and segments for a completed job."""
    job = await _get_job_or_404(job_id, db)

    if job.transcript_text is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcript not yet available for this job.",
        )

    return {
        "job_id": str(job.id),
        "title": job.title,
        "detected_language": job.detected_language,
        "duration_seconds": job.duration_seconds,
        "transcript_text": job.transcript_text,
        "transcript_segments": job.transcript_segments,
    }


# ── GET /api/jobs/{id}/document — generated summary document ────────────
@router.get("/jobs/{job_id}/document")
async def get_document(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Return the generated summary and related data for a completed job."""
    job = await _get_job_or_404(job_id, db)

    if job.summary_text is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not yet available for this job.",
        )

    return {
        "job_id": str(job.id),
        "title": job.title,
        "reading_depth": job.reading_depth,
        "summary_text": job.summary_text,
        "summary_sections": job.summary_sections,
        "key_takeaways": job.key_takeaways,
        "topics": job.topics,
    }


# ── GET /api/jobs/{id}/download/{format} — file download ────────────────
@router.get("/jobs/{job_id}/download/{fmt}")
async def download_file(
    job_id: uuid.UUID,
    fmt: str,
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    """Download the generated PDF, TXT, or SRT file for a completed job."""
    job = await _get_job_or_404(job_id, db)

    format_map = {
        "pdf": (job.pdf_path, "application/pdf"),
        "txt": (job.txt_path, "text/plain"),
        "srt": (job.srt_path, "application/x-subrip"),
    }

    fmt_lower = fmt.lower()
    if fmt_lower not in format_map:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format '{fmt}'. Allowed: pdf, txt, srt.",
        )

    file_path_str, media_type = format_map[fmt_lower]

    if not file_path_str or not Path(file_path_str).is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{fmt.upper()} file not available for this job.",
        )

    # Build a human-friendly download filename
    base_name = job.title or str(job.id)[:8]
    safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in base_name)
    download_name = f"{safe_name}.{fmt_lower}"

    return FileResponse(
        path=file_path_str,
        media_type=media_type,
        filename=download_name,
    )


# ── DELETE /api/jobs/{id} — delete job and associated files ──────────────
# response_model=None is required: with a 204 status, FastAPI asserts at
# route registration if any response model is inferred (the `-> None`
# annotation alone was enough to trigger it) — the app failed to boot.
@router.delete(
    "/jobs/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def delete_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a job record and clean up any associated files on disk."""
    job = await _get_job_or_404(job_id, db)

    # Remove generated files
    for path_str in (job.file_path, job.pdf_path, job.txt_path, job.srt_path):
        if path_str:
            p = Path(path_str)
            if p.is_file():
                try:
                    p.unlink()
                    logger.info("Deleted file %s", p)
                except OSError as exc:
                    logger.warning("Failed to delete %s: %s", p, exc)

    await db.delete(job)
    await db.flush()
    logger.info("Deleted job %s", job_id)
