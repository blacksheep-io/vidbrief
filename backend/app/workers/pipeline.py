"""
VidBrief - Job Processing Pipeline
Runs a single job end-to-end: extract → transcribe → AI summarize → outputs.
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Awaitable, Callable, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.database import async_session_factory
from app.models.job import Job, JobStatus, SourceType
from app.services.ai.engine import (
    AIEngine,
    GeneratedDocument,
    LLMProvider,
    ReadingDepth,
)
from app.services.extraction.base import (
    ExtractionProvider,
    TranscriptResult,
)
from app.services.extraction.youtube import YouTubeProvider
from app.services.extraction.downsub import DownSubProvider
from app.services.pdf.generator import PDFGenerator
from app.services.transcription.whisper_provider import WhisperProvider

logger = logging.getLogger(__name__)

# Type alias for dependency injection (used by tests)
ProviderFactory = Callable[[], ExtractionProvider]


# ── LLM construction ──────────────────────────────────────────────────────
def build_llm() -> LLMProvider:
    """Build the LLM provider from application settings."""
    provider = settings.LLM_PROVIDER.lower()

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise RuntimeError(
                "LLM_PROVIDER=openai but OPENAI_API_KEY is not configured. "
                "Set it in the .env file."
            )
        return LLMProvider("openai", settings.OPENAI_API_KEY, settings.OPENAI_MODEL)

    if provider == "google":
        if not settings.GOOGLE_API_KEY:
            raise RuntimeError(
                "LLM_PROVIDER=google but GOOGLE_API_KEY is not configured. "
                "Set it in the .env file."
            )
        return LLMProvider("google", settings.GOOGLE_API_KEY, settings.GOOGLE_MODEL)

    if provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not configured. "
                "Set it in the .env file."
            )
        return LLMProvider("anthropic", settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)

    raise RuntimeError(
        f"Unsupported LLM_PROVIDER '{settings.LLM_PROVIDER}'. "
        "Supported providers: openai, google, anthropic."
    )


# ── Transcript extraction ─────────────────────────────────────────────────
async def extract_transcript(
    job: Job,
    provider: Optional[ExtractionProvider] = None,
) -> TranscriptResult:
    """Extract a transcript for the job, using an injected provider when given."""
    if provider is not None:
        return await provider.extract(
            job.source_url or job.file_path or "",
            language=job.source_language,
        )

    if job.source_type == SourceType.youtube:
        if not job.source_url:
            raise ValueError("YouTube job has no source_url.")

        # Try DownSub first if configured
        downsub = DownSubProvider()
        if await downsub.is_available():
            try:
                logger.info("Extracting YouTube transcript via DownSub API...")
                return await downsub.extract(job.source_url)
            except Exception as exc:
                logger.warning(
                    f"DownSub extraction failed ({exc}), falling back to YouTubeProvider."
                )

        youtube = YouTubeProvider()
        if not await youtube.is_available():
            raise RuntimeError(
                "yt-dlp is not installed; YouTube transcript extraction is unavailable."
            )
        return await youtube.extract(job.source_url)

    if job.source_type == SourceType.upload:
        if not job.file_path:
            raise ValueError("Upload job has no file_path.")
        whisper = WhisperProvider(
            model_size=settings.WHISPER_MODEL_SIZE,
            device=settings.WHISPER_DEVICE,
            compute_type=settings.WHISPER_COMPUTE_TYPE,
        )
        if not await whisper.is_available():
            raise RuntimeError(
                "faster-whisper is not installed; local transcription is unavailable."
            )
        language = job.source_language if job.source_language not in (None, "auto") else None
        return await whisper.extract(job.file_path, language=language)

    raise ValueError(f"Unsupported source type: {job.source_type}")


# ── Helpers ───────────────────────────────────────────────────────────────
def _segments_to_json(transcript: TranscriptResult) -> dict:
    return {
        "segments": [
            {
                "start": seg.start_time,
                "end": seg.end_time,
                "text": seg.text,
                "speaker": seg.speaker,
                "language": seg.language,
            }
            for seg in transcript.segments
        ]
    }


def _document_to_json(document: GeneratedDocument) -> dict:
    return {
        "sections": [
            {
                "title": section.title,
                "content": section.content,
                "section_type": section.section_type,
                "subsections": [
                    {"title": sub.title, "content": sub.content}
                    for sub in section.subsections
                ],
            }
            for section in document.sections
        ],
        "definitions": document.definitions,
    }


def _output_paths(job: Job, output_dir: Path) -> tuple[Path, Path, Path]:
    stem = f"{job.id.hex}"
    return (
        output_dir / f"{stem}-transcript.txt",
        output_dir / f"{stem}-transcript.srt",
        output_dir / f"{stem}-summary.pdf",
    )


# ── Main pipeline ─────────────────────────────────────────────────────────
async def process_job(
    job_id: uuid.UUID,
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    transcript_provider: Optional[ExtractionProvider] = None,
    llm_provider: Optional[LLMProvider] = None,
    output_dir: Optional[str | Path] = None,
) -> Job:
    """Run the full processing pipeline for one job.

    Progress is committed to the database after every stage so the API can
    report live status to polling clients. On failure the job is marked
    ``failed`` with an error message and the exception is re-raised.
    """
    out_dir = Path(output_dir) if output_dir else Path(settings.OUTPUT_DIR).resolve()

    async with session_factory() as session:
        result = await session.execute(select(Job).where(Job.id == job_id))
        job = result.scalar_one_or_none()
        if job is None:
            raise ValueError(f"Job {job_id} not found.")

        if job.status != JobStatus.pending:
            logger.info("Job %s not pending (status=%s); skipping.", job_id, job.status)
            return job

        now = datetime.now(timezone.utc)
        job.status = JobStatus.extracting
        job.processing_started_at = now
        await session.commit()

        try:
            # ── Stage 1: extract transcript ─────────────────────────────
            transcript = await extract_transcript(job, provider=transcript_provider)

            if transcript.full_text and len(transcript.full_text) > settings.MAX_TRANSCRIPT_LENGTH:
                raise RuntimeError(
                    f"Transcript too long ({len(transcript.full_text)} chars); "
                    f"limit is {settings.MAX_TRANSCRIPT_LENGTH}."
                )

            job.status = JobStatus.transcribing
            job.title = transcript.title or job.title
            job.duration_seconds = transcript.duration_seconds
            job.detected_language = transcript.language
            job.transcript_text = transcript.full_text
            job.transcript_segments = _segments_to_json(transcript)

            txt_path, srt_path, pdf_path = _output_paths(job, out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            await asyncio.to_thread(txt_path.write_text, transcript.full_text, encoding="utf-8")
            await asyncio.to_thread(srt_path.write_text, transcript.to_srt(), encoding="utf-8")
            job.txt_path = str(txt_path)
            job.srt_path = str(srt_path)
            await session.commit()
            logger.info("Job %s transcript saved (%d segments).", job_id, len(transcript.segments))

            # ── Stage 2: AI summarization ───────────────────────────────
            job.status = JobStatus.processing
            await session.commit()

            llm = llm_provider if llm_provider is not None else build_llm()
            engine = AIEngine(
                llm,
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
            )

            reading_depth = ReadingDepth(job.reading_depth.value if hasattr(job.reading_depth, "value") else str(job.reading_depth))
            output_language = job.output_language or "same"
            if output_language == "same":
                output_language = transcript.language or "en"

            document = await asyncio.to_thread(
                engine.process,
                transcript.segments,
                transcript.full_text,
                reading_depth=reading_depth,
                source_language=transcript.language or "en",
                output_language=output_language,
                include_timestamps=job.include_timestamps,
                preserve_examples=job.preserve_examples,
                extract_definitions=job.extract_definitions,
                include_takeaways=job.include_takeaways,
                title=job.title or "",
            )

            job.summary_text = document.summary
            job.summary_sections = _document_to_json(document)
            job.key_takeaways = document.key_takeaways
            job.topics = document.topics
            job.token_usage = {
                "total_tokens": document.total_tokens_used,
                "provider": llm.provider,
                "model": llm.model,
            }
            await session.commit()
            logger.info("Job %s AI document generated.", job_id)

            # ── Stage 3: PDF generation ─────────────────────────────────
            job.status = JobStatus.generating_pdf
            await session.commit()

            generator = PDFGenerator()
            await asyncio.to_thread(generator.generate, document, pdf_path)
            job.pdf_path = str(pdf_path)

            # ── Done ────────────────────────────────────────────────────
            job.status = JobStatus.completed
            job.processing_completed_at = datetime.now(timezone.utc)
            await session.commit()
            logger.info("Job %s completed successfully.", job_id)

        except Exception as exc:
            logger.exception("Job %s failed.", job_id)
            try:
                await session.rollback()
            except Exception:  # noqa: BLE001
                pass
            await _mark_failed(session_factory, job_id, exc)
            raise

    return job


async def _mark_failed(
    session_factory: async_sessionmaker[AsyncSession],
    job_id: uuid.UUID,
    exc: Exception,
) -> None:
    """Persist failure state in a fresh session (the working one may be broken)."""
    message = f"{type(exc).__name__}: {exc}"[:4000]
    try:
        async with session_factory() as session:
            job = await session.get(Job, job_id)
            if job is not None:
                job.status = JobStatus.failed
                job.error_message = message
                job.processing_completed_at = datetime.now(timezone.utc)
                await session.commit()
    except Exception:  # noqa: BLE001
        logger.exception("Could not persist failure state for job %s", job_id)
