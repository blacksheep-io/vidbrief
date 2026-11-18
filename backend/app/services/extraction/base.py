"""
VidBrief - Transcript Extraction Base
Provider-independent extraction architecture.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TranscriptFormat(str, Enum):
    TXT = "txt"
    SRT = "srt"
    VTT = "vtt"


@dataclass
class TranscriptSegment:
    """A normalized transcript segment."""
    start_time: float  # seconds
    end_time: float    # seconds
    text: str
    speaker: Optional[str] = None
    language: Optional[str] = None


@dataclass
class TranscriptResult:
    """Unified result from any extraction provider."""
    segments: list[TranscriptSegment] = field(default_factory=list)
    full_text: str = ""
    language: str = "en"
    duration_seconds: float = 0.0
    source_format: TranscriptFormat = TranscriptFormat.TXT
    title: Optional[str] = None
    raw_srt: Optional[str] = None
    raw_vtt: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    @property
    def segment_count(self) -> int:
        return len(self.segments)

    def to_srt(self) -> str:
        """Convert segments to SRT format."""
        lines = []
        for i, seg in enumerate(self.segments, 1):
            start = self._format_srt_time(seg.start_time)
            end = self._format_srt_time(seg.end_time)
            lines.append(f"{i}")
            lines.append(f"{start} --> {end}")
            lines.append(seg.text)
            lines.append("")
        return "\n".join(lines)

    def to_txt(self) -> str:
        """Convert segments to plain text."""
        return "\n".join(seg.text for seg in self.segments)

    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        """Format seconds to SRT time format HH:MM:SS,mmm"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


class ExtractionProvider(ABC):
    """Base class for transcript extraction providers."""

    @abstractmethod
    async def extract(self, source: str, **kwargs) -> TranscriptResult:
        """
        Extract transcript from source.
        
        Args:
            source: YouTube URL or file path
            **kwargs: Provider-specific options
            
        Returns:
            TranscriptResult with normalized segments
        """
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if this provider is configured and available."""
        ...

    @abstractmethod
    def supports_source(self, source: str) -> bool:
        """Check if this provider can handle the given source."""
        ...
