"""Unified speech analysis pipeline combining STT, fluency, pronunciation, and prosody."""

import logging
from dataclasses import dataclass
from pathlib import Path

from app.speech.pronunciation import (
    PronunciationEvaluator,
    PronunciationResult,
    get_pronunciation_evaluator,
)
from app.speech.prosody import (
    ProsodyAnalyzer,
    ProsodyResult,
    get_prosody_analyzer,
)
from app.youtube.stt import (
    FluencyMetrics,
    STTResult,
    transcribe_with_fluency,
)

logger = logging.getLogger(__name__)


@dataclass
class SpeechAnalysisResult:
    """Complete speech analysis results."""

    # STT and fluency
    transcript: str
    fluency: FluencyMetrics | None

    # Pronunciation
    pronunciation: PronunciationResult | None

    # Prosody
    prosody: ProsodyResult | None

    # Overall metrics
    total_duration: float
    analysis_time: float  # Time taken to analyze

    @property
    def overall_scores(self) -> dict:
        """Get overall scores for each dimension."""
        scores = {}

        # Fluency score
        if self.fluency:
            scores["fluency"] = self.fluency.fluency_score

        # Pronunciation score
        if self.pronunciation:
            scores["pronunciation"] = self.pronunciation.overall_score

        # Intonation score (from prosody)
        if self.prosody:
            scores["intonation"] = self.prosody.intonation_score

        return scores

    @property
    def composite_score(self) -> float:
        """
        Calculate weighted composite score (0-100).

        Weights based on OPIc evaluation criteria:
        - Pronunciation: 35%
        - Fluency: 35%
        - Intonation: 30%
        """
        scores = self.overall_scores
        weights = {
            "pronunciation": 0.35,
            "fluency": 0.35,
            "intonation": 0.30,
        }

        total_weight = 0
        weighted_sum = 0

        for key, weight in weights.items():
            if key in scores:
                weighted_sum += scores[key] * weight
                total_weight += weight

        if total_weight > 0:
            return round(weighted_sum / total_weight * (total_weight / sum(weights.values())), 1)
        return 0.0

    @property
    def feedback_summary(self) -> dict:
        """Generate summary feedback for each dimension."""
        feedback = {}

        # Fluency feedback
        if self.fluency:
            if self.fluency.wpm < 100:
                feedback["fluency"] = "Speaking rate is slow. Try to speak more naturally without long pauses."
            elif self.fluency.wpm > 180:
                feedback["fluency"] = "Speaking rate is fast. Slow down for clearer articulation."
            elif self.fluency.pause_count > 5:
                feedback["fluency"] = "Too many long pauses detected. Practice continuous speech."
            elif self.fluency.filler_count > 10:
                feedback["fluency"] = f"Many filler words detected ({self.fluency.filler_count}). Practice reducing 'um', 'uh', etc."
            else:
                feedback["fluency"] = "Good fluency with natural speaking pace."

        # Pronunciation feedback
        if self.pronunciation:
            weak_words = self.pronunciation.weak_words
            if len(weak_words) > 5:
                words_list = ", ".join([w.word for w in weak_words[:5]])
                feedback["pronunciation"] = f"Several pronunciation issues detected. Focus on: {words_list}"
            elif weak_words:
                words_list = ", ".join([w.word for w in weak_words])
                feedback["pronunciation"] = f"Minor pronunciation issues with: {words_list}"
            else:
                feedback["pronunciation"] = "Good pronunciation overall."

        # Intonation feedback
        if self.prosody:
            if self.prosody.pitch_std < 20:
                feedback["intonation"] = "Speech sounds monotone. Practice varying pitch for emphasis."
            elif self.prosody.pitch_std > 100:
                feedback["intonation"] = "Pitch variation is excessive. Aim for more controlled intonation."
            elif self.prosody.speaking_rate < 2:
                feedback["intonation"] = "Very slow rhythm. Practice natural sentence flow."
            else:
                feedback["intonation"] = "Good intonation with natural pitch variation."

        return feedback


class SpeechAnalyzer:
    """
    Unified speech analyzer that combines:
    - STT (Speech-to-Text) with word timestamps
    - Fluency metrics (WPM, pauses, filler words)
    - Pronunciation evaluation (GOP scores)
    - Prosody analysis (pitch, rhythm, intensity)
    """

    def __init__(
        self,
        skip_pronunciation: bool = False,
        skip_prosody: bool = False,
    ):
        """
        Initialize speech analyzer.

        Args:
            skip_pronunciation: Skip pronunciation analysis (faster)
            skip_prosody: Skip prosody analysis (faster)
        """
        self.skip_pronunciation = skip_pronunciation
        self.skip_prosody = skip_prosody

        self._prosody_analyzer: ProsodyAnalyzer | None = None
        self._pronunciation_evaluator: PronunciationEvaluator | None = None

    @property
    def prosody_analyzer(self) -> ProsodyAnalyzer:
        """Get or create prosody analyzer."""
        if self._prosody_analyzer is None:
            self._prosody_analyzer = get_prosody_analyzer()
        return self._prosody_analyzer

    @property
    def pronunciation_evaluator(self) -> PronunciationEvaluator:
        """Get or create pronunciation evaluator."""
        if self._pronunciation_evaluator is None:
            self._pronunciation_evaluator = get_pronunciation_evaluator()
        return self._pronunciation_evaluator

    def analyze(self, audio_path: str | Path) -> SpeechAnalysisResult | None:
        """
        Perform complete speech analysis.

        Args:
            audio_path: Path to audio file

        Returns:
            SpeechAnalysisResult or None if analysis fails
        """
        import time

        audio_path = Path(audio_path)
        start_time = time.time()

        if not audio_path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return None

        logger.info(f"Starting speech analysis: {audio_path.name}")

        # Step 1: STT with fluency metrics
        stt_result = transcribe_with_fluency(audio_path)

        if stt_result is None:
            logger.error("STT failed, cannot continue analysis")
            return None

        transcript = stt_result.text
        fluency = stt_result.fluency

        # Get duration from fluency or estimate
        total_duration = fluency.total_duration if fluency else 0.0

        # Step 2: Pronunciation evaluation (optional)
        pronunciation = None
        if not self.skip_pronunciation:
            try:
                pronunciation = self.pronunciation_evaluator.evaluate(
                    audio_path, transcript
                )
            except Exception as e:
                logger.warning(f"Pronunciation analysis failed: {e}")

        # Step 3: Prosody analysis (optional)
        prosody = None
        if not self.skip_prosody:
            try:
                prosody = self.prosody_analyzer.analyze(audio_path)
                if prosody and total_duration == 0:
                    total_duration = prosody.total_duration
            except Exception as e:
                logger.warning(f"Prosody analysis failed: {e}")

        analysis_time = time.time() - start_time

        result = SpeechAnalysisResult(
            transcript=transcript,
            fluency=fluency,
            pronunciation=pronunciation,
            prosody=prosody,
            total_duration=total_duration,
            analysis_time=round(analysis_time, 2),
        )

        logger.info(
            f"Speech analysis complete in {analysis_time:.1f}s: "
            f"composite_score={result.composite_score}"
        )

        return result

    def analyze_quick(self, audio_path: str | Path) -> SpeechAnalysisResult | None:
        """
        Perform quick analysis (STT + fluency only).

        Useful for real-time feedback during practice.

        Args:
            audio_path: Path to audio file

        Returns:
            SpeechAnalysisResult with only fluency metrics
        """
        import time

        audio_path = Path(audio_path)
        start_time = time.time()

        stt_result = transcribe_with_fluency(audio_path)

        if stt_result is None:
            return None

        analysis_time = time.time() - start_time
        total_duration = stt_result.fluency.total_duration if stt_result.fluency else 0

        return SpeechAnalysisResult(
            transcript=stt_result.text,
            fluency=stt_result.fluency,
            pronunciation=None,
            prosody=None,
            total_duration=total_duration,
            analysis_time=round(analysis_time, 2),
        )

    def unload_models(self):
        """Unload all loaded models to free memory."""
        if self._pronunciation_evaluator:
            self._pronunciation_evaluator.unload_model()
        logger.info("Speech analyzer models unloaded")


# Module-level instance
_analyzer: SpeechAnalyzer | None = None


def get_speech_analyzer() -> SpeechAnalyzer:
    """Get or create singleton SpeechAnalyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = SpeechAnalyzer()
    return _analyzer


def analyze_speech(audio_path: str | Path) -> SpeechAnalysisResult | None:
    """
    Convenience function for complete speech analysis.

    Args:
        audio_path: Path to audio file

    Returns:
        SpeechAnalysisResult or None
    """
    analyzer = get_speech_analyzer()
    return analyzer.analyze(audio_path)


def analyze_speech_quick(audio_path: str | Path) -> SpeechAnalysisResult | None:
    """
    Convenience function for quick speech analysis (STT + fluency only).

    Args:
        audio_path: Path to audio file

    Returns:
        SpeechAnalysisResult with fluency metrics only
    """
    analyzer = get_speech_analyzer()
    return analyzer.analyze_quick(audio_path)
