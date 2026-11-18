"""
VidBrief - Whisper Audio Transcription Provider
Uses faster-whisper for local audio/video transcription.
"""
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from .base import ExtractionProvider, TranscriptResult, TranscriptSegment, TranscriptFormat

logger = logging.getLogger(__name__)

SUPPORTED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.ogg', '.m4a', '.wma', '.aac'}
SUPPORTED_VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.wmv'}
SUPPORTED_EXTENSIONS = SUPPORTED_AUDIO_EXTENSIONS | SUPPORTED_VIDEO_EXTENSIONS


class WhisperProvider(ExtractionProvider):
    """
    Transcribe audio/video files using faster-whisper.
    Supports CPU and GPU inference with configurable model size.
    """
    
    def __init__(
        self,
        model_size: str = "base",
        device: str = "cpu",
        compute_type: str = "int8",
    ):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self._model = None
        self._available = None
    
    async def is_available(self) -> bool:
        """Check if faster-whisper is installed."""
        if self._available is None:
            try:
                from faster_whisper import WhisperModel
                self._available = True
            except ImportError:
                self._available = False
                logger.warning("faster-whisper not installed. Local transcription unavailable.")
        return self._available
    
    def supports_source(self, source: str) -> bool:
        """Check if source is a supported audio/video file."""
        path = Path(source)
        return path.exists() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    
    def _get_model(self):
        """Lazy-load the Whisper model."""
        if self._model is None:
            from faster_whisper import WhisperModel
            logger.info(
                f"Loading Whisper model: {self.model_size} "
                f"(device={self.device}, compute_type={self.compute_type})"
            )
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
            logger.info("Whisper model loaded successfully")
        return self._model
    
    async def extract(self, source: str, **kwargs) -> TranscriptResult:
        """Transcribe audio/video file using faster-whisper."""
        source_path = Path(source)
        if not source_path.exists():
            raise FileNotFoundError(f"File not found: {source}")
        
        # Extract audio if video file
        audio_path = source
        temp_audio = None
        
        if source_path.suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS:
            logger.info(f"Extracting audio from video: {source_path.name}")
            temp_audio = tempfile.NamedTemporaryFile(
                suffix='.wav', delete=False
            )
            temp_audio.close()
            
            try:
                self._extract_audio(str(source_path), temp_audio.name)
                audio_path = temp_audio.name
            except Exception as e:
                if os.path.exists(temp_audio.name):
                    os.unlink(temp_audio.name)
                raise RuntimeError(f"Failed to extract audio: {e}")
        
        try:
            model = self._get_model()
            
            language = kwargs.get('language')
            # None means auto-detect
            
            logger.info(f"Transcribing: {source_path.name}")
            
            segments_gen, info = model.transcribe(
                audio_path,
                language=language if language != 'auto' else None,
                beam_size=5,
                best_of=5,
                word_timestamps=False,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=200,
                ),
            )
            
            segments = []
            for seg in segments_gen:
                segments.append(TranscriptSegment(
                    start_time=seg.start,
                    end_time=seg.end,
                    text=seg.text.strip(),
                    language=info.language,
                ))
            
            full_text = ' '.join(seg.text for seg in segments)
            duration = info.duration if hasattr(info, 'duration') else (
                segments[-1].end_time if segments else 0.0
            )
            
            detected_language = info.language
            language_probability = info.language_probability
            
            logger.info(
                f"Transcription complete: {len(segments)} segments, "
                f"language={detected_language} ({language_probability:.1%}), "
                f"duration={duration:.1f}s"
            )
            
            result = TranscriptResult(
                segments=segments,
                full_text=full_text,
                language=detected_language,
                duration_seconds=duration,
                source_format=TranscriptFormat.TXT,
                title=source_path.stem,
                metadata={
                    'filename': source_path.name,
                    'language_probability': language_probability,
                    'model_size': self.model_size,
                    'device': self.device,
                }
            )
            
            # Generate SRT
            result.raw_srt = result.to_srt()
            
            return result
        
        finally:
            # Clean up temporary audio file
            if temp_audio and os.path.exists(temp_audio.name):
                os.unlink(temp_audio.name)
    
    @staticmethod
    def _extract_audio(video_path: str, output_path: str):
        """Extract audio from video using ffmpeg."""
        cmd = [
            'ffmpeg', '-i', video_path,
            '-vn',  # No video
            '-acodec', 'pcm_s16le',  # WAV format
            '-ar', '16000',  # 16kHz sample rate (optimal for Whisper)
            '-ac', '1',  # Mono
            '-y',  # Overwrite
            output_path,
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        
        if result.returncode != 0:
            raise RuntimeError(
                f"ffmpeg failed: {result.stderr[:500]}"
            )
