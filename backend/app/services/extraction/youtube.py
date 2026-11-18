"""
VidBrief - YouTube Transcript Extraction via yt-dlp
Uses yt-dlp to fetch available subtitles/captions from YouTube videos.
"""
import json
import logging
import re
import tempfile
from pathlib import Path
from typing import Optional

from .base import ExtractionProvider, TranscriptResult, TranscriptSegment, TranscriptFormat

logger = logging.getLogger(__name__)

# YouTube URL patterns
YOUTUBE_PATTERNS = [
    r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})',
    r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})',
    r'(?:https?://)?youtu\.be/([a-zA-Z0-9_-]{11})',
    r'(?:https?://)?(?:www\.)?youtube\.com/shorts/([a-zA-Z0-9_-]{11})',
]


def extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL."""
    for pattern in YOUTUBE_PATTERNS:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def parse_srt(srt_text: str) -> list[TranscriptSegment]:
    """Parse SRT format into transcript segments."""
    segments = []
    blocks = re.split(r'\n\s*\n', srt_text.strip())
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue
        
        # Parse timestamp line
        time_match = re.match(
            r'(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})',
            lines[1]
        )
        if not time_match:
            continue
        
        g = time_match.groups()
        start = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
        end = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        
        text = ' '.join(lines[2:]).strip()
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        if text:
            segments.append(TranscriptSegment(
                start_time=start,
                end_time=end,
                text=text,
            ))
    
    return segments


def parse_vtt(vtt_text: str) -> list[TranscriptSegment]:
    """Parse VTT format into transcript segments."""
    segments = []
    # Remove VTT header
    content = re.sub(r'^WEBVTT.*?\n\n', '', vtt_text, flags=re.DOTALL)
    blocks = re.split(r'\n\s*\n', content.strip())
    
    for block in blocks:
        lines = block.strip().split('\n')
        
        # Find the timestamp line
        time_line = None
        text_lines = []
        for line in lines:
            if '-->' in line:
                time_line = line
            elif time_line is not None:
                text_lines.append(line)
        
        if not time_line:
            continue
        
        time_match = re.match(
            r'(\d{2}):(\d{2}):(\d{2})[.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[.](\d{3})',
            time_line
        )
        if not time_match:
            # Try without hours
            time_match = re.match(
                r'(\d{2}):(\d{2})[.](\d{3})\s*-->\s*(\d{2}):(\d{2})[.](\d{3})',
                time_line
            )
            if time_match:
                g = time_match.groups()
                start = int(g[0]) * 60 + int(g[1]) + int(g[2]) / 1000
                end = int(g[3]) * 60 + int(g[4]) + int(g[5]) / 1000
            else:
                continue
        else:
            g = time_match.groups()
            start = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
            end = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        
        text = ' '.join(text_lines).strip()
        text = re.sub(r'<[^>]+>', '', text)
        
        if text:
            segments.append(TranscriptSegment(
                start_time=start,
                end_time=end,
                text=text,
            ))
    
    return segments


class YouTubeProvider(ExtractionProvider):
    """
    Extract transcripts from YouTube using yt-dlp.
    Uses yt-dlp to list and download available subtitles.
    """
    
    def __init__(self):
        self._yt_dlp_available = None
    
    async def is_available(self) -> bool:
        """Check if yt-dlp is available."""
        if self._yt_dlp_available is None:
            try:
                import yt_dlp
                self._yt_dlp_available = True
            except ImportError:
                self._yt_dlp_available = False
                logger.warning("yt-dlp not installed. YouTube extraction unavailable.")
        return self._yt_dlp_available
    
    def supports_source(self, source: str) -> bool:
        """Check if source is a YouTube URL."""
        return extract_video_id(source) is not None
    
    async def extract(self, source: str, **kwargs) -> TranscriptResult:
        """Extract transcript from YouTube URL."""
        import yt_dlp
        
        video_id = extract_video_id(source)
        if not video_id:
            raise ValueError(f"Invalid YouTube URL: {source}")
        
        preferred_langs = kwargs.get('languages', ['en', 'bn', 'bn-BD'])
        
        logger.info(f"Extracting transcript for YouTube video: {video_id}")
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # First, get video info and available subtitles
            ydl_opts = {
                'skip_download': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': preferred_langs,
                'subtitlesformat': 'srt/vtt/best',
                'outtmpl': str(Path(tmpdir) / '%(id)s'),
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info = ydl.extract_info(source, download=True)
                except Exception as e:
                    raise RuntimeError(f"Failed to extract video info: {e}")
            
            title = info.get('title', f'YouTube Video {video_id}')
            duration = info.get('duration', 0)
            
            # Find downloaded subtitle files
            subtitle_files = list(Path(tmpdir).glob(f"{video_id}*.srt")) + \
                           list(Path(tmpdir).glob(f"{video_id}*.vtt"))
            
            if not subtitle_files:
                raise RuntimeError(
                    f"No subtitles available for video {video_id}. "
                    "The video may not have captions. "
                    "Consider using audio transcription instead."
                )
            
            # Prefer manual subs over auto-generated
            sub_file = subtitle_files[0]
            for f in subtitle_files:
                # Manual subs usually don't have 'auto' in filename
                if 'auto' not in f.name.lower():
                    sub_file = f
                    break
            
            content = sub_file.read_text(encoding='utf-8')
            
            # Detect language from filename
            detected_lang = "en"
            for lang in preferred_langs:
                if lang in sub_file.name:
                    detected_lang = lang
                    break
            
            # Parse based on format
            if sub_file.suffix == '.srt':
                segments = parse_srt(content)
                raw_srt = content
                source_format = TranscriptFormat.SRT
            else:
                segments = parse_vtt(content)
                raw_srt = None
                source_format = TranscriptFormat.VTT
            
            # Deduplicate overlapping segments
            segments = self._deduplicate_segments(segments)
            
            full_text = ' '.join(seg.text for seg in segments)
            
            return TranscriptResult(
                segments=segments,
                full_text=full_text,
                language=detected_lang,
                duration_seconds=float(duration) if duration else 0.0,
                source_format=source_format,
                title=title,
                raw_srt=raw_srt if raw_srt else None,
                metadata={
                    'video_id': video_id,
                    'source_url': source,
                    'channel': info.get('uploader', ''),
                    'upload_date': info.get('upload_date', ''),
                }
            )
    
    @staticmethod
    def _deduplicate_segments(segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
        """Remove duplicate/overlapping segments from auto-generated captions."""
        if not segments:
            return segments
        
        deduped = [segments[0]]
        for seg in segments[1:]:
            prev = deduped[-1]
            # Skip if text is identical to previous
            if seg.text.strip() == prev.text.strip():
                # Extend the previous segment's end time
                prev.end_time = max(prev.end_time, seg.end_time)
                continue
            # Skip if text is a substring of previous (auto-caption artifacts)
            if seg.text.strip() in prev.text.strip():
                continue
            deduped.append(seg)
        
        return deduped
