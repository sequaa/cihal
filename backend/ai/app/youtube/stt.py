"""Speech-to-text using MLX Whisper (Apple Silicon optimized)."""

import logging
import time
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)


@dataclass
class STTResult:
    """Result of speech-to-text conversion."""

    text: str
    elapsed_seconds: float
    model: str
    language: str | None = None
    segments: list[dict] | None = None

    @property
    def word_count(self) -> int:
        """Approximate word count."""
        return len(self.text.split())


def transcribe_audio(audio_path: str | Path) -> STTResult | None:
    """
    Transcribe audio file to text using MLX Whisper.

    Args:
        audio_path: Path to audio file (mp3, wav, m4a, etc.)

    Returns:
        STTResult with transcribed text, or None on failure
    """
    settings = get_settings()
    audio_path = Path(audio_path)

    if not audio_path.exists():
        logger.error(f"Audio file not found: {audio_path}")
        return None

    try:
        manager = get_model_manager()
        start = time.time()

        result = manager.transcribe(str(audio_path))

        elapsed = time.time() - start

        stt_result = STTResult(
            text=result.get("text", "").strip(),
            elapsed_seconds=round(elapsed, 2),
            model=f"whisper-{settings.whisper_model}",
            language=result.get("language"),
            segments=result.get("segments"),
        )

        logger.info(
            f"Transcribed {audio_path.name} in {stt_result.elapsed_seconds}s, "
            f"~{stt_result.word_count} words"
        )

        return stt_result

    except Exception as e:
        logger.error(f"Failed to transcribe audio: {e}")
        return None


def transcribe_with_timestamps(audio_path: str | Path) -> STTResult | None:
    """
    Transcribe audio with timestamp markers.

    Returns text with [MM:SS] timestamps at segment boundaries.
    """
    result = transcribe_audio(audio_path)

    if result is None or not result.segments:
        return result

    # Format segments with timestamps
    formatted_lines = []
    for segment in result.segments:
        start_time = segment.get("start", 0)
        minutes = int(start_time // 60)
        seconds = int(start_time % 60)
        text = segment.get("text", "").strip()
        if text:
            formatted_lines.append(f"[{minutes:02d}:{seconds:02d}] {text}")

    result.text = "\n".join(formatted_lines)
    return result


async def transcribe_audio_async(audio_path: str | Path) -> STTResult | None:
    """
    Async version of transcribe_audio.

    Uses GPU lock to prevent concurrent heavy operations.
    """
    import asyncio

    manager = get_model_manager()

    async with manager.gpu_lock:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, transcribe_audio, audio_path)

        # Clear whisper cache after transcription
        manager.unload_whisper()

        return result
