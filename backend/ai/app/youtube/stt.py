"""Speech-to-text using MLX Whisper (Apple Silicon optimized)."""

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.config import get_settings
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)

# Common filler words in English
FILLER_WORDS = {
    "um", "uh", "er", "ah", "like", "you know", "i mean",
    "so", "well", "basically", "actually", "literally",
    "right", "okay", "sort of", "kind of",
}


@dataclass
class WordTimestamp:
    """A word with its timing information."""

    word: str
    start: float
    end: float
    probability: float = 1.0

    @property
    def duration(self) -> float:
        """Duration of the word in seconds."""
        return self.end - self.start


@dataclass
class FluencyMetrics:
    """Fluency metrics extracted from speech."""

    wpm: float  # Words per minute
    pause_count: int  # Number of pauses > 2 seconds
    pause_total_duration: float  # Total pause time in seconds
    filler_count: int  # Number of filler words
    filler_words: list[str]  # Detected filler words
    speaking_duration: float  # Actual speaking time (excluding pauses)
    total_duration: float  # Total audio duration

    @property
    def pause_ratio(self) -> float:
        """Ratio of pause time to total duration."""
        if self.total_duration == 0:
            return 0.0
        return self.pause_total_duration / self.total_duration

    @property
    def fluency_score(self) -> float:
        """
        Simple fluency score (0-100).

        Based on WPM, pause ratio, and filler ratio.
        """
        # Ideal WPM for OPIc is around 120-150
        wpm_score = min(100, max(0, 100 - abs(135 - self.wpm) * 0.5))

        # Penalize for too many pauses
        pause_penalty = min(30, self.pause_ratio * 100)

        # Penalize for filler words (1 point per filler)
        filler_penalty = min(20, self.filler_count * 2)

        return max(0, wpm_score - pause_penalty - filler_penalty)


@dataclass
class STTResult:
    """Result of speech-to-text conversion."""

    text: str
    elapsed_seconds: float
    model: str
    language: str | None = None
    segments: list[dict] | None = None
    word_timestamps: list[WordTimestamp] = field(default_factory=list)
    fluency: FluencyMetrics | None = None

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


def _extract_word_timestamps(segments: list[dict]) -> list[WordTimestamp]:
    """
    Extract word-level timestamps from Whisper segments.

    Args:
        segments: Whisper output segments

    Returns:
        List of WordTimestamp objects
    """
    words = []

    for segment in segments:
        # Check if word-level timestamps are available
        if "words" in segment:
            for word_info in segment["words"]:
                words.append(
                    WordTimestamp(
                        word=word_info.get("word", "").strip(),
                        start=word_info.get("start", 0),
                        end=word_info.get("end", 0),
                        probability=word_info.get("probability", 1.0),
                    )
                )
        else:
            # Fallback: estimate from segment timing
            text = segment.get("text", "").strip()
            segment_words = text.split()
            if not segment_words:
                continue

            start = segment.get("start", 0)
            end = segment.get("end", 0)
            duration_per_word = (end - start) / len(segment_words)

            for i, word in enumerate(segment_words):
                word_start = start + i * duration_per_word
                words.append(
                    WordTimestamp(
                        word=word,
                        start=word_start,
                        end=word_start + duration_per_word,
                        probability=0.5,  # Lower confidence for estimated
                    )
                )

    return words


def _compute_fluency_metrics(
    word_timestamps: list[WordTimestamp],
    total_duration: float | None = None,
) -> FluencyMetrics:
    """
    Compute fluency metrics from word timestamps.

    Args:
        word_timestamps: List of WordTimestamp objects
        total_duration: Total audio duration (if known)

    Returns:
        FluencyMetrics object
    """
    if not word_timestamps:
        return FluencyMetrics(
            wpm=0,
            pause_count=0,
            pause_total_duration=0,
            filler_count=0,
            filler_words=[],
            speaking_duration=0,
            total_duration=total_duration or 0,
        )

    # Calculate total duration from words if not provided
    if total_duration is None:
        total_duration = word_timestamps[-1].end

    # Count words and detect fillers
    word_count = len(word_timestamps)
    detected_fillers = []

    for wt in word_timestamps:
        word_lower = wt.word.lower().strip(".,!?")
        if word_lower in FILLER_WORDS:
            detected_fillers.append(wt.word)

    # Detect pauses (gaps > 2 seconds between words)
    pause_threshold = 2.0
    pauses = []

    for i in range(1, len(word_timestamps)):
        gap = word_timestamps[i].start - word_timestamps[i - 1].end
        if gap > pause_threshold:
            pauses.append(gap)

    pause_total = sum(pauses)

    # Calculate speaking duration (excluding pauses)
    speaking_duration = total_duration - pause_total

    # Words per minute
    wpm = 0
    if speaking_duration > 0:
        wpm = (word_count / speaking_duration) * 60

    return FluencyMetrics(
        wpm=round(wpm, 1),
        pause_count=len(pauses),
        pause_total_duration=round(pause_total, 2),
        filler_count=len(detected_fillers),
        filler_words=detected_fillers,
        speaking_duration=round(speaking_duration, 2),
        total_duration=round(total_duration, 2),
    )


def transcribe_with_fluency(audio_path: str | Path) -> STTResult | None:
    """
    Transcribe audio and compute fluency metrics.

    This is the recommended function for speech evaluation as it provides:
    - Full transcription
    - Word-level timestamps
    - Fluency metrics (WPM, pauses, filler words)

    Args:
        audio_path: Path to audio file

    Returns:
        STTResult with word timestamps and fluency metrics
    """
    settings = get_settings()
    audio_path = Path(audio_path)

    if not audio_path.exists():
        logger.error(f"Audio file not found: {audio_path}")
        return None

    try:
        manager = get_model_manager()
        start = time.time()

        # Request word-level timestamps from Whisper
        import mlx_whisper

        result = mlx_whisper.transcribe(
            str(audio_path),
            path_or_hf_repo=f"mlx-community/whisper-{settings.whisper_model}",
            word_timestamps=True,
        )

        elapsed = time.time() - start

        # Extract word timestamps
        segments = result.get("segments", [])
        word_timestamps = _extract_word_timestamps(segments)

        # Get total duration from segments
        total_duration = None
        if segments:
            total_duration = segments[-1].get("end", 0)

        # Compute fluency metrics
        fluency = _compute_fluency_metrics(word_timestamps, total_duration)

        stt_result = STTResult(
            text=result.get("text", "").strip(),
            elapsed_seconds=round(elapsed, 2),
            model=f"whisper-{settings.whisper_model}",
            language=result.get("language"),
            segments=segments,
            word_timestamps=word_timestamps,
            fluency=fluency,
        )

        logger.info(
            f"Transcribed {audio_path.name} in {stt_result.elapsed_seconds}s, "
            f"~{stt_result.word_count} words, WPM: {fluency.wpm}"
        )

        return stt_result

    except Exception as e:
        logger.error(f"Failed to transcribe audio with fluency: {e}")
        return None


async def transcribe_with_fluency_async(audio_path: str | Path) -> STTResult | None:
    """
    Async version of transcribe_with_fluency.

    Uses GPU lock to prevent concurrent heavy operations.
    """
    import asyncio

    manager = get_model_manager()

    async with manager.gpu_lock:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, transcribe_with_fluency, audio_path
        )

        # Clear whisper cache after transcription
        manager.unload_whisper()

        return result
