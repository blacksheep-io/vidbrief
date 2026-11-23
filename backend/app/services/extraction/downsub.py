"""
VidBrief - DownSub Transcript Extraction Provider
Extracts captions and subtitles from YouTube URLs via the DownSub service/API.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

import httpx

from app.core.config import settings
from .base import (
    ExtractionProvider,
    TranscriptFormat,
    TranscriptResult,
    TranscriptSegment,
)
from .youtube import extract_video_id, parse_srt, parse_vtt

logger = logging.getLogger(__name__)


class DownSubProvider(ExtractionProvider):
    """
    DownSub API subtitle provider.
    Connects to the documented DownSub API endpoint when configured with API credentials.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        timeout_seconds: float = 30.0,
    ):
        self.api_key = api_key or settings.DOWNSUB_API_KEY
        self.api_url = api_url or settings.DOWNSUB_API_URL or "https://api.downsub.com"
        self.timeout_seconds = timeout_seconds

    async def is_available(self) -> bool:
        """
        Check if DownSub API is configured.
        Returns True only if an actual API key is present and not a placeholder.
        """
        if not self.api_key:
            return False
        clean_key = self.api_key.strip().lower()
        if "your-downsub-api-key" in clean_key or clean_key in ("none", ""):
            return False
        return True

    def supports_source(self, source: str) -> bool:
        """Check if source is a YouTube URL supported by DownSub."""
        return extract_video_id(source) is not None

    async def extract(self, source: str, **kwargs) -> TranscriptResult:
        """
        Extract subtitles using the DownSub API.
        If credentials are not configured, raises a clear RuntimeError indicating the pending integration.
        """
        if not await self.is_available():
            raise RuntimeError(
                "DownSubProvider is pending configuration: DOWNSUB_API_KEY is not set or contains a placeholder. "
                "Please configure a valid DownSub API key in .env or fallback to YouTubeProvider (yt-dlp)."
            )

        video_id = extract_video_id(source)
        if not video_id:
            raise ValueError(f"Invalid YouTube URL: {source}")

        preferred_langs = kwargs.get("languages", ["en", "bn", "bn-BD"])
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "User-Agent": f"{settings.APP_NAME}/1.0",
        }

        logger.info(f"Querying DownSub API for video: {video_id}")

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            try:
                # DownSub API query
                resp = await client.post(
                    f"{self.api_url.rstrip('/')}/v1/subtitles",
                    json={"url": source, "languages": preferred_langs},
                    headers=headers,
                )
            except httpx.TimeoutException:
                raise RuntimeError("DownSub API timed out while fetching subtitles.")
            except httpx.HTTPError as exc:
                raise RuntimeError(f"DownSub API network error: {exc}")

            if resp.status_code == 401 or resp.status_code == 403:
                raise RuntimeError("DownSub API authentication failed: invalid API key or exhausted credits.")

            if resp.status_code != 200:
                raise RuntimeError(
                    f"DownSub API error (HTTP {resp.status_code}): {resp.text[:300]}"
                )

            data = resp.json()
            subtitles_list = data.get("subtitles", [])
            if not subtitles_list:
                raise RuntimeError(
                    f"No captions found on DownSub for video {video_id} in languages: {preferred_langs}"
                )

            # Find matching subtitle track
            target_sub = subtitles_list[0]
            for sub in subtitles_list:
                lang_code = sub.get("language", "").lower()
                if any(p.lower() in lang_code for p in preferred_langs):
                    target_sub = sub
                    break

            # Fetch content
            raw_content = target_sub.get("content")
            sub_format = target_sub.get("format", "srt").lower()

            if not raw_content and "url" in target_sub:
                sub_resp = await client.get(target_sub["url"], headers=headers)
                raw_content = sub_resp.text

            if not raw_content:
                raise RuntimeError(f"DownSub returned empty subtitle content for {video_id}.")

            detected_lang = target_sub.get("language", "en")
            title = data.get("title", f"YouTube Video {video_id}")

            if "vtt" in sub_format:
                segments = parse_vtt(raw_content)
                source_fmt = TranscriptFormat.VTT
            else:
                segments = parse_srt(raw_content)
                source_fmt = TranscriptFormat.SRT

            full_text = " ".join(seg.text for seg in segments)
            duration = segments[-1].end_time if segments else 0.0

            return TranscriptResult(
                segments=segments,
                full_text=full_text,
                language=detected_lang,
                duration_seconds=float(duration),
                source_format=source_fmt,
                title=title,
                raw_srt=raw_content if source_fmt == TranscriptFormat.SRT else None,
                metadata={
                    "provider": "downsub",
                    "video_id": video_id,
                    "source_url": source,
                },
            )
