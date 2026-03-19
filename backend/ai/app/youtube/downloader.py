"""YouTube audio downloader using yt-dlp."""

import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yt_dlp

logger = logging.getLogger(__name__)


@dataclass
class VideoMetadata:
    """Metadata extracted from YouTube video."""

    video_id: str
    title: str
    channel: str
    duration: int  # seconds
    upload_date: str | None


@dataclass
class DownloadResult:
    """Result of audio download."""

    video_id: str
    audio_path: Path
    metadata: VideoMetadata
    format: str


def get_video_metadata(video_id: str) -> VideoMetadata | None:
    """Get video metadata without downloading."""
    url = f"https://www.youtube.com/watch?v={video_id}"

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            return VideoMetadata(
                video_id=video_id,
                title=info.get("title", "Untitled"),
                channel=info.get("channel", info.get("uploader", "Unknown")),
                duration=info.get("duration", 0),
                upload_date=info.get("upload_date"),
            )
    except Exception as e:
        error_msg = str(e).lower()
        if "members" in error_msg or "vip" in error_msg or "membership" in error_msg:
            raise
        logger.error(f"Failed to get metadata for {video_id}: {e}")
        return None


def download_audio(
    video_id: str,
    output_dir: str | Path | None = None,
    max_duration: int = 7200,
) -> DownloadResult | None:
    """
    Download audio from YouTube video.

    Args:
        video_id: YouTube video ID
        output_dir: Directory to save audio (default: temp directory)
        max_duration: Maximum video duration in seconds (default: 2 hours)

    Returns:
        DownloadResult with audio file path, or None on failure
    """
    url = f"https://www.youtube.com/watch?v={video_id}"

    if output_dir is None:
        output_dir = Path(tempfile.gettempdir()) / "youtube_audio"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_template = str(output_dir / f"{video_id}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Get info first to check duration
            info = ydl.extract_info(url, download=False)

            duration = info.get("duration", 0)
            if duration > max_duration:
                logger.error(
                    f"Video {video_id} is too long: {duration}s > {max_duration}s"
                )
                return None

            metadata = VideoMetadata(
                video_id=video_id,
                title=info.get("title", "Untitled"),
                channel=info.get("channel", info.get("uploader", "Unknown")),
                duration=duration,
                upload_date=info.get("upload_date"),
            )

            # Download
            ydl.download([url])

            audio_path = output_dir / f"{video_id}.mp3"
            if not audio_path.exists():
                logger.error(f"Audio file not found after download: {audio_path}")
                return None

            logger.info(f"Downloaded audio for {video_id}: {audio_path}")

            return DownloadResult(
                video_id=video_id,
                audio_path=audio_path,
                metadata=metadata,
                format="mp3",
            )

    except Exception as e:
        error_msg = str(e).lower()
        if "members" in error_msg or "vip" in error_msg or "membership" in error_msg:
            raise  # Let upstream (extractor.py) handle as MembershipRestrictedError
        logger.error(f"Failed to download audio for {video_id}: {e}")
        return None


def cleanup_audio(audio_path: Path) -> None:
    """Remove downloaded audio file."""
    try:
        if audio_path.exists():
            audio_path.unlink()
            logger.debug(f"Cleaned up audio file: {audio_path}")
    except Exception as e:
        logger.warning(f"Failed to cleanup audio file {audio_path}: {e}")
