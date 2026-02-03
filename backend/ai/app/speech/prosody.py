"""Prosody (pitch, rhythm, intensity) analysis using Parselmouth (Praat)."""

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ProsodyResult:
    """Results from prosody analysis."""

    # Pitch (fundamental frequency)
    pitch_mean: float  # Hz
    pitch_std: float  # Standard deviation (variability)
    pitch_min: float  # Minimum pitch
    pitch_max: float  # Maximum pitch
    pitch_range: float  # Max - Min

    # Intensity (volume/stress)
    intensity_mean: float  # dB
    intensity_std: float  # Standard deviation

    # Rhythm
    speaking_rate: float  # Syllables per second (estimated)
    rhythm_variability: float  # Coefficient of variation of syllable durations

    # Duration
    total_duration: float  # Seconds
    voiced_duration: float  # Time with voicing detected

    @property
    def pitch_variability_score(self) -> float:
        """
        Score for pitch variability (0-100).

        Higher is better - monotone speech scores lower.
        Ideal range for natural speech: 30-80 Hz std dev.
        """
        if self.pitch_std < 10:
            return 20  # Very monotone
        elif self.pitch_std < 30:
            return 50 + (self.pitch_std - 10) * 1.5
        elif self.pitch_std < 80:
            return 80 + (self.pitch_std - 30) * 0.4
        else:
            return max(50, 100 - (self.pitch_std - 80) * 0.5)  # Too variable

    @property
    def intonation_score(self) -> float:
        """
        Combined intonation score (0-100).

        Based on pitch variability and range.
        """
        var_score = self.pitch_variability_score

        # Pitch range contribution (ideal: 50-150 Hz)
        if self.pitch_range < 30:
            range_score = 30
        elif self.pitch_range < 50:
            range_score = 30 + (self.pitch_range - 30) * 2
        elif self.pitch_range < 150:
            range_score = 70 + (self.pitch_range - 50) * 0.3
        else:
            range_score = max(60, 100 - (self.pitch_range - 150) * 0.2)

        return (var_score * 0.6 + range_score * 0.4)


class ProsodyAnalyzer:
    """
    Analyzes prosodic features of speech using Parselmouth (Praat wrapper).

    Prosody includes:
    - Pitch (fundamental frequency F0)
    - Intensity (loudness/stress patterns)
    - Rhythm (timing and syllable patterns)
    """

    def __init__(
        self,
        pitch_floor: float = 75.0,
        pitch_ceiling: float = 500.0,
    ):
        """
        Initialize prosody analyzer.

        Args:
            pitch_floor: Minimum expected pitch (Hz), default for adult speech
            pitch_ceiling: Maximum expected pitch (Hz)
        """
        self.pitch_floor = pitch_floor
        self.pitch_ceiling = pitch_ceiling

    def analyze(self, audio_path: str | Path) -> ProsodyResult | None:
        """
        Analyze prosodic features of an audio file.

        Args:
            audio_path: Path to audio file

        Returns:
            ProsodyResult or None if analysis fails
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return None

        try:
            import parselmouth
            from parselmouth.praat import call

            # Load audio
            sound = parselmouth.Sound(str(audio_path))
            total_duration = sound.get_total_duration()

            # Extract pitch
            pitch = call(
                sound,
                "To Pitch",
                0.0,  # Time step (0 = auto)
                self.pitch_floor,
                self.pitch_ceiling,
            )

            # Get pitch values (excluding unvoiced frames)
            pitch_values = pitch.selected_array["frequency"]
            voiced_frames = pitch_values[pitch_values > 0]

            if len(voiced_frames) == 0:
                logger.warning("No voiced frames detected in audio")
                return self._empty_result(total_duration)

            # Pitch statistics
            pitch_mean = float(np.mean(voiced_frames))
            pitch_std = float(np.std(voiced_frames))
            pitch_min = float(np.min(voiced_frames))
            pitch_max = float(np.max(voiced_frames))
            pitch_range = pitch_max - pitch_min

            # Voiced duration estimation
            frame_duration = pitch.get_time_step()
            voiced_duration = len(voiced_frames) * frame_duration

            # Extract intensity
            intensity = call(sound, "To Intensity", 100.0, 0.0, "yes")
            # Use intensity.values matrix directly (Parselmouth returns 2D array)
            intensity_values = intensity.values.T.flatten()

            # Filter out -200 dB (silence markers) and undefined values
            intensity_values = np.array(intensity_values)
            valid_intensity = intensity_values[
                (intensity_values > -100) & np.isfinite(intensity_values)
            ]

            if len(valid_intensity) > 0:
                intensity_mean = float(np.mean(valid_intensity))
                intensity_std = float(np.std(valid_intensity))
            else:
                intensity_mean = 0.0
                intensity_std = 0.0

            # Estimate speaking rate (syllables per second)
            # Using intensity peaks as syllable nuclei approximation
            speaking_rate = self._estimate_speaking_rate(intensity, total_duration)

            # Rhythm variability (using intensity envelope)
            rhythm_variability = self._compute_rhythm_variability(intensity)

            result = ProsodyResult(
                pitch_mean=round(pitch_mean, 1),
                pitch_std=round(pitch_std, 1),
                pitch_min=round(pitch_min, 1),
                pitch_max=round(pitch_max, 1),
                pitch_range=round(pitch_range, 1),
                intensity_mean=round(intensity_mean, 1),
                intensity_std=round(intensity_std, 1),
                speaking_rate=round(speaking_rate, 2),
                rhythm_variability=round(rhythm_variability, 3),
                total_duration=round(total_duration, 2),
                voiced_duration=round(voiced_duration, 2),
            )

            logger.info(
                f"Prosody analysis complete: pitch={pitch_mean:.1f}Hz, "
                f"std={pitch_std:.1f}Hz, rate={speaking_rate:.1f} syl/s"
            )

            return result

        except ImportError:
            logger.error("Parselmouth not installed. Run: pip install praat-parselmouth")
            return None
        except Exception as e:
            logger.error(f"Prosody analysis failed: {e}")
            return None

    def _estimate_speaking_rate(self, intensity, total_duration: float) -> float:
        """
        Estimate syllables per second from intensity contour.

        Uses intensity peaks as approximation for syllable nuclei.
        """
        try:
            from parselmouth.praat import call

            # Count intensity peaks (syllable approximation)
            # Using Praat's built-in peak counting
            num_peaks = call(
                intensity,
                "Get number of peaks",
                1.5,  # Minimum dB difference
            )

            if total_duration > 0:
                return num_peaks / total_duration
            return 0.0

        except Exception:
            return 0.0

    def _compute_rhythm_variability(self, intensity) -> float:
        """
        Compute rhythm variability as coefficient of variation.

        Higher values indicate more variable (potentially less fluent) rhythm.
        """
        try:
            # Use intensity.values directly instead of Praat call
            values = intensity.values.T.flatten()
            values = np.array(values)
            values = values[(values > -100) & np.isfinite(values)]  # Filter silence

            if len(values) > 1:
                mean_val = np.mean(values)
                if mean_val > 0:
                    return float(np.std(values) / mean_val)
            return 0.0

        except Exception:
            return 0.0

    def _empty_result(self, duration: float) -> ProsodyResult:
        """Return empty result for failed analysis."""
        return ProsodyResult(
            pitch_mean=0.0,
            pitch_std=0.0,
            pitch_min=0.0,
            pitch_max=0.0,
            pitch_range=0.0,
            intensity_mean=0.0,
            intensity_std=0.0,
            speaking_rate=0.0,
            rhythm_variability=0.0,
            total_duration=duration,
            voiced_duration=0.0,
        )


# Module-level instance
_analyzer: ProsodyAnalyzer | None = None


def get_prosody_analyzer() -> ProsodyAnalyzer:
    """Get or create singleton ProsodyAnalyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = ProsodyAnalyzer()
    return _analyzer


def analyze_prosody(audio_path: str | Path) -> ProsodyResult | None:
    """Convenience function for prosody analysis."""
    analyzer = get_prosody_analyzer()
    return analyzer.analyze(audio_path)
