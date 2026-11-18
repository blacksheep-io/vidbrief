"""End-to-end tests for the job processing pipeline (no Redis/Postgres needed)."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from app.models.job import Job, JobStatus, ReadingDepth, SourceType
from app.services.ai.engine import LLMProvider
from app.services.extraction.base import (
    ExtractionProvider,
    TranscriptFormat,
    TranscriptResult,
    TranscriptSegment,
)
from app.workers.pipeline import process_job


class FakeTranscriptProvider(ExtractionProvider):
    """Returns a canned transcript; records the source it was asked for."""

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.requested_source: str | None = None

    async def is_available(self) -> bool:
        return True

    def supports_source(self, source: str) -> bool:
        return True

    async def extract(self, source: str, **kwargs) -> TranscriptResult:
        self.requested_source = source
        if self.fail:
            raise RuntimeError("boom: simulated extraction failure")
        return TranscriptResult(
            segments=[
                TranscriptSegment(0.0, 5.0, "Hello world intro"),
                TranscriptSegment(5.0, 10.0, "The main point is explained here"),
                TranscriptSegment(10.0, 15.0, "Final conclusion"),
            ],
            full_text="Hello world intro The main point is explained here Final conclusion",
            language="en",
            duration_seconds=15.0,
            source_format=TranscriptFormat.TXT,
            title="Pipeline Test Video",
            metadata={},
        )


class FakeLLM(LLMProvider):
    def __init__(self):
        super().__init__("openai", "fake-key", "fake-model")

    def complete(self, messages, temperature=0.3, max_tokens=4096) -> str:
        prompt = messages[-1]["content"] if messages else ""
        if "TRANSCRIPT SEGMENT:" in prompt:
            return (
                '{"main_topics": ["Main point"], '
                '"content": "Chunk content.", '
                '"definitions": [{"term": "T", "definition": "D"}], '
                '"key_points": ["K1"], "examples": ["E1"]}'
            )
        return "## Section\n\nSynthesized body.\n\n## Key Takeaways\n\nTake it away."


async def _create_job(session_factory, *, source_type=SourceType.upload, tmp_path: Path | None = None) -> Job:
    if source_type == SourceType.upload:
        dummy = tmp_path / "sample.mp4"
        dummy.write_bytes(b"\x00\x00 fake media bytes")
        file_path = str(dummy)
    else:
        file_path = None

    job = Job(
        id=uuid.uuid4(),
        source_type=source_type,
        source_url="https://youtube.com/watch?v=dQw4w9WgXcQ" if source_type == SourceType.youtube else None,
        file_path=file_path,
        original_filename="sample.mp4" if source_type == SourceType.upload else None,
        status=JobStatus.pending,
        reading_depth=ReadingDepth.smart_notes,
        source_language="auto",
        output_language="en",
        include_timestamps=True,
        preserve_examples=True,
        extract_definitions=True,
        include_takeaways=True,
    )
    async with session_factory() as session:
        session.add(job)
        await session.commit()
    return job


async def test_process_job_upload_end_to_end(session_factory, tmp_path):
    job = await _create_job(session_factory, tmp_path=tmp_path)

    processed = await process_job(
        job.id,
        session_factory=session_factory,
        transcript_provider=FakeTranscriptProvider(),
        llm_provider=FakeLLM(),
        output_dir=tmp_path / "outputs",
    )

    assert processed.status == JobStatus.completed
    assert processed.title == "Pipeline Test Video"
    assert processed.duration_seconds == 15.0
    assert processed.detected_language == "en"
    assert "main point" in processed.transcript_text.lower()
    assert processed.transcript_segments["segments"][0]["start"] == 0.0
    assert processed.summary_text
    assert processed.summary_sections["sections"][0]["title"] == "Section"
    assert processed.key_takeaways
    assert processed.topics
    assert processed.token_usage["provider"] == "openai"
    assert processed.error_message is None
    assert processed.processing_started_at is not None
    assert processed.processing_completed_at is not None

    # Generated files exist on disk
    assert Path(processed.txt_path).is_file()
    assert Path(processed.srt_path).is_file()
    pdf = Path(processed.pdf_path)
    assert pdf.is_file()
    assert pdf.read_bytes().startswith(b"%PDF")


async def test_process_job_youtube_uses_source_url(session_factory, tmp_path):
    job = await _create_job(session_factory, source_type=SourceType.youtube, tmp_path=tmp_path)
    provider = FakeTranscriptProvider()

    await process_job(
        job.id,
        session_factory=session_factory,
        transcript_provider=provider,
        llm_provider=FakeLLM(),
        output_dir=tmp_path / "outputs",
    )

    assert provider.requested_source == job.source_url
    assert job.source_url in provider.requested_source


async def test_process_job_failure_marks_failed(session_factory, tmp_path):
    job = await _create_job(session_factory, tmp_path=tmp_path)

    with pytest.raises(RuntimeError, match="boom"):
        await process_job(
            job.id,
            session_factory=session_factory,
            transcript_provider=FakeTranscriptProvider(fail=True),
            llm_provider=FakeLLM(),
            output_dir=tmp_path / "outputs",
        )

    async with session_factory() as session:
        reloaded = await session.get(Job, job.id)
        assert reloaded.status == JobStatus.failed
        assert "boom" in reloaded.error_message
        assert reloaded.processing_completed_at is not None


async def test_process_job_skips_non_pending(session_factory, tmp_path):
    job = await _create_job(session_factory, tmp_path=tmp_path)
    async with session_factory() as session:
        loaded = await session.get(Job, job.id)
        loaded.status = JobStatus.completed
        await session.commit()

    result = await process_job(
        job.id,
        session_factory=session_factory,
        transcript_provider=FakeTranscriptProvider(),
        llm_provider=FakeLLM(),
        output_dir=tmp_path / "outputs",
    )

    # Skipped: still completed, transcript untouched
    assert result.status == JobStatus.completed
    assert result.transcript_text is None


async def test_process_job_missing_job_raises(session_factory, tmp_path):
    with pytest.raises(ValueError, match="not found"):
        await process_job(
            uuid.uuid4(),
            session_factory=session_factory,
            output_dir=tmp_path / "outputs",
        )
