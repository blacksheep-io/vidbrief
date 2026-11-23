"""Tests for transcript extraction: SRT/VTT parsing, dedupe, URL handling."""

from __future__ import annotations

from app.services.extraction.base import TranscriptResult, TranscriptSegment
from app.services.extraction.youtube import (
    extract_video_id,
    parse_srt,
    parse_vtt,
    YouTubeProvider,
)


# ── YouTube URL parsing ───────────────────────────────────────────────────
def test_extract_video_id_watch():
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_video_id_short():
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_video_id_embed_and_shorts():
    assert extract_video_id("https://www.youtube.com/embed/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_video_id_invalid():
    assert extract_video_id("https://example.com/watch?v=abc") is None
    assert extract_video_id("not a url") is None


# ── SRT parsing ───────────────────────────────────────────────────────────
SRT_SAMPLE = """1
00:00:01,000 --> 00:00:03,500
Hello world

2
00:00:03,500 --> 00:00:06,000
<i>Second</i> line

3
00:00:06,000 --> 00:00:08,250
Third line
"""


def test_parse_srt():
    segments = parse_srt(SRT_SAMPLE)
    assert len(segments) == 3
    assert segments[0].start_time == 1.0
    assert segments[0].end_time == 3.5
    assert segments[0].text == "Hello world"
    assert segments[1].text == "Second line"  # HTML stripped
    assert segments[2].start_time == 6.0


def test_parse_srt_empty():
    assert parse_srt("") == []


# ── VTT parsing ───────────────────────────────────────────────────────────
VTT_SAMPLE = """WEBVTT

00:00:01.000 --> 00:00:03.500
Hello world

00:03.500 --> 00:06.000
No hours here

00:00:06.000 --> 00:00:08.250
<v Roger Bingham>Speaker tag</v>
"""


def test_parse_vtt():
    segments = parse_vtt(VTT_SAMPLE)
    assert len(segments) == 3
    assert segments[0].start_time == 1.0
    assert segments[0].end_time == 3.5
    assert segments[0].text == "Hello world"
    # mm:ss.mmm format without hours
    assert segments[1].start_time == 3.5
    assert segments[1].end_time == 6.0
    # VTT voice tags are stripped of their markup
    assert "Speaker tag" in segments[2].text


# ── Segment deduplication ─────────────────────────────────────────────────
def test_deduplicate_segments():
    segments = [
        TranscriptSegment(0.0, 2.0, "Hello there"),
        TranscriptSegment(2.0, 4.0, "Hello there"),  # identical text
        TranscriptSegment(4.0, 6.0, "Hello"),        # substring of previous
        TranscriptSegment(6.0, 8.0, "New content"),
    ]
    result = YouTubeProvider._deduplicate_segments(segments)
    assert [s.text for s in result] == ["Hello there", "New content"]
    # First segment's end time extended to cover the duplicate
    assert result[0].end_time == 4.0


# ── SRT serialization ─────────────────────────────────────────────────────
def test_to_srt_formatting():
    result = TranscriptResult(
        segments=[
            TranscriptSegment(0.0, 1.5, "First"),
            TranscriptSegment(3661.25, 3663.0, "Second"),  # 1h01m01.250
        ],
        full_text="First Second",
    )
    srt = result.to_srt()
    assert "00:00:00,000 --> 00:00:01,500" in srt
    assert "01:01:01,250 --> 01:01:03,000" in srt
    assert srt.splitlines()[2] == "First"


def test_to_txt_formatting():
    result = TranscriptResult(
        segments=[TranscriptSegment(0, 1, "A"), TranscriptSegment(1, 2, "B")],
        full_text="A B",
    )
    assert result.to_txt() == "A\nB"


# ── DownSub Provider tests ────────────────────────────────────────────────
import pytest
from app.services.extraction.downsub import DownSubProvider


@pytest.mark.asyncio
async def test_downsub_unconfigured():
    provider = DownSubProvider(api_key="your-downsub-api-key-here")
    assert await provider.is_available() is False
    assert provider.supports_source("https://www.youtube.com/watch?v=dQw4w9WgXcQ") is True

    with pytest.raises(RuntimeError, match="pending configuration"):
        await provider.extract("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

