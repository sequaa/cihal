"""YouTube transcript extraction using youtube-transcript-api v1.0+."""

import logging
from dataclasses import dataclass

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

logger = logging.getLogger(__name__)

# Singleton API instance
_ytt_api: YouTubeTranscriptApi | None = None


def _get_api() -> YouTubeTranscriptApi:
    """Get or create YouTubeTranscriptApi instance."""
    global _ytt_api
    if _ytt_api is None:
        _ytt_api = YouTubeTranscriptApi()
    return _ytt_api


@dataclass
class TranscriptSegment:
    """A segment of transcript with timing information."""

    text: str
    start: float
    duration: float

    @property
    def end(self) -> float:
        return self.start + self.duration


@dataclass
class TranscriptResult:
    """Result of transcript extraction."""

    video_id: str
    segments: list[TranscriptSegment]
    language: str
    is_generated: bool

    @property
    def full_text(self) -> str:
        """Get full transcript text without timing."""
        return " ".join(seg.text for seg in self.segments)

    @property
    def text_with_timestamps(self) -> str:
        """Get transcript with timestamps in [MM:SS] format."""
        lines = []
        for seg in self.segments:
            minutes = int(seg.start // 60)
            seconds = int(seg.start % 60)
            lines.append(f"[{minutes:02d}:{seconds:02d}] {seg.text}")
        return "\n".join(lines)


def extract_video_id(url_or_id: str) -> str:
    """Extract video ID from YouTube URL or return as-is if already an ID."""
    if len(url_or_id) == 11 and "/" not in url_or_id:
        return url_or_id

    # Handle various YouTube URL formats
    import re

    patterns = [
        r"(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:embed/)([a-zA-Z0-9_-]{11})",
        r"(?:shorts/)([a-zA-Z0-9_-]{11})",
    ]

    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)

    raise ValueError(f"Could not extract video ID from: {url_or_id}")


def get_manual_transcript(
    video_id: str, languages: list[str] | None = None
) -> TranscriptResult | None:
    """
    Get manual (non-auto-generated) transcript from YouTube.

    Args:
        video_id: YouTube video ID
        languages: Preferred languages in order (default: ['en', 'ko'])

    Returns:
        TranscriptResult if manual transcript found, None otherwise
    """
    if languages is None:
        languages = ["en", "ko"]

    try:
        api = _get_api()
        transcript_list = api.list(video_id)

        # Try to find manual transcript in preferred languages
        for lang in languages:
            try:
                transcript = transcript_list.find_manually_created_transcript([lang])
                fetched = transcript.fetch()

                segments = [
                    TranscriptSegment(
                        text=snippet.text,
                        start=snippet.start,
                        duration=snippet.duration,
                    )
                    for snippet in fetched.snippets
                ]

                logger.info(
                    f"Found manual transcript for {video_id} in {fetched.language}"
                )
                return TranscriptResult(
                    video_id=video_id,
                    segments=segments,
                    language=fetched.language_code,
                    is_generated=False,
                )
            except NoTranscriptFound:
                continue

        # No manual transcript found in preferred languages
        logger.info(f"No manual transcript found for {video_id}")
        return None

    except TranscriptsDisabled:
        logger.warning(f"Transcripts disabled for video {video_id}")
        return None
    except VideoUnavailable:
        logger.error(f"Video unavailable: {video_id}")
        return None
    except Exception as e:
        logger.error(f"Error fetching transcript for {video_id}: {e}")
        return None


def get_any_transcript(
    video_id: str, languages: list[str] | None = None
) -> TranscriptResult | None:
    """
    Get any available transcript (manual preferred, auto-generated as fallback).

    Note: This includes auto-generated transcripts which may have lower accuracy.
    Use get_manual_transcript() if you only want manual transcripts.
    """
    if languages is None:
        languages = ["en", "ko"]

    # First try manual transcript
    result = get_manual_transcript(video_id, languages)
    if result:
        return result

    # Fall back to auto-generated
    try:
        api = _get_api()
        transcript_list = api.list(video_id)

        for lang in languages:
            try:
                transcript = transcript_list.find_generated_transcript([lang])
                fetched = transcript.fetch()

                segments = [
                    TranscriptSegment(
                        text=snippet.text,
                        start=snippet.start,
                        duration=snippet.duration,
                    )
                    for snippet in fetched.snippets
                ]

                logger.info(
                    f"Found auto-generated transcript for {video_id} in {fetched.language}"
                )
                return TranscriptResult(
                    video_id=video_id,
                    segments=segments,
                    language=fetched.language_code,
                    is_generated=True,
                )
            except NoTranscriptFound:
                continue

        return None

    except Exception as e:
        logger.error(f"Error fetching any transcript for {video_id}: {e}")
        return None
