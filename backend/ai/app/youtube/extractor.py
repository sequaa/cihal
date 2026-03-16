"""Unified YouTube content extractor with fallback strategy."""

import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from app.config import get_settings
from app.youtube.transcript import (
    extract_video_id,
    get_manual_transcript,
    TranscriptResult,
)
from app.youtube.downloader import (
    download_audio,
    cleanup_audio,
    get_video_metadata,
    VideoMetadata,
)
from app.youtube.stt import transcribe_with_timestamps, STTResult

logger = logging.getLogger(__name__)


class MembershipRestrictedError(Exception):
    """Raised when a video is membership-restricted and cannot be accessed."""
    pass


class ExtractionMethod(str, Enum):
    """Method used to extract content from video."""

    TRANSCRIPT = "transcript"
    STT = "stt"


@dataclass
class ExtractedContent:
    """Content extracted from YouTube video."""

    video_id: str
    text: str
    text_with_timestamps: str | None
    method: ExtractionMethod
    metadata: VideoMetadata | None
    language: str | None = None


def extract_content(
    url_or_id: str,
    prefer_manual_only: bool = True,
    languages: list[str] | None = None,
) -> ExtractedContent | None:
    """
    Extract text content from YouTube video using fallback strategy.

    Strategy:
    1. Try to get manual (non-auto-generated) transcript
    2. If not available, download audio and use Gemini STT

    Args:
        url_or_id: YouTube URL or video ID
        prefer_manual_only: If True, skip auto-generated transcripts (use STT instead)
        languages: Preferred languages for transcript (default: ['en', 'ko'])

    Returns:
        ExtractedContent with text and metadata, or None on failure
    """
    settings = get_settings()

    if languages is None:
        languages = ["en", "ko"]

    try:
        video_id = extract_video_id(url_or_id)
        logger.info(f"Extracting content from video: {video_id}")

        # Step 1: Try manual transcript
        transcript = get_manual_transcript(video_id, languages)

        if transcript and not transcript.is_generated:
            logger.info(
                f"Using manual transcript for {video_id} ({transcript.language})"
            )

            # Get video metadata separately
            metadata = get_video_metadata(video_id)

            return ExtractedContent(
                video_id=video_id,
                text=transcript.full_text,
                text_with_timestamps=transcript.text_with_timestamps,
                method=ExtractionMethod.TRANSCRIPT,
                metadata=metadata,
                language=transcript.language,
            )

        # Step 2: Fallback to STT
        logger.info(f"No manual transcript found, using STT for {video_id}")

        download_result = download_audio(
            video_id,
            output_dir=settings.temp_video_dir,
            max_duration=settings.max_video_duration,
        )

        if not download_result:
            logger.error(f"Failed to download audio for {video_id}")
            return None

        try:
            stt_result = transcribe_with_timestamps(download_result.audio_path)

            if not stt_result:
                logger.error(f"Failed to transcribe audio for {video_id}")
                return None

            # Parse timestamped text to separate plain text
            plain_text = _remove_timestamps(stt_result.text)

            return ExtractedContent(
                video_id=video_id,
                text=plain_text,
                text_with_timestamps=stt_result.text,
                method=ExtractionMethod.STT,
                metadata=download_result.metadata,
                language="en",  # Gemini STT is primarily for English
            )

        finally:
            # Always cleanup audio file
            cleanup_audio(download_result.audio_path)

    except Exception as e:
        error_msg = str(e).lower()
        # Propagate membership-restricted errors so upstream can mark as SKIPPED
        if "members" in error_msg or "vip" in error_msg or "membership" in error_msg:
            raise MembershipRestrictedError(str(e)) from e
        logger.error(f"Failed to extract content from {url_or_id}: {e}")
        return None


def _remove_timestamps(text: str) -> str:
    """Remove [MM:SS] timestamps from text."""
    import re

    # Remove timestamp patterns like [00:00] or [01:23]
    return re.sub(r"\[\d{2}:\d{2}\]\s*", "", text)


async def extract_content_async(
    url_or_id: str,
    prefer_manual_only: bool = True,
    languages: list[str] | None = None,
) -> ExtractedContent | None:
    """
    Async version of extract_content.

    Note: Currently wraps sync implementation. True async support
    would require async versions of youtube-transcript-api and yt-dlp.
    """
    import asyncio

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None, extract_content, url_or_id, prefer_manual_only, languages
    )
