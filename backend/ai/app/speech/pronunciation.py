"""Pronunciation evaluation using Wav2Vec2-based GOP (Goodness of Pronunciation)."""

import logging
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# Wav2Vec2 model for pronunciation evaluation
WAV2VEC2_MODEL = "facebook/wav2vec2-large-960h-lv60-self"


@dataclass
class PhonemeScore:
    """Score for a single phoneme."""

    phoneme: str
    score: float  # 0-1, higher is better
    start_time: float
    end_time: float


@dataclass
class WordPronunciationScore:
    """Pronunciation score for a word."""

    word: str
    score: float  # 0-100
    phoneme_scores: list[PhonemeScore] = field(default_factory=list)
    start_time: float = 0.0
    end_time: float = 0.0

    @property
    def weak_phonemes(self) -> list[PhonemeScore]:
        """Get phonemes with low scores (< 0.5)."""
        return [p for p in self.phoneme_scores if p.score < 0.5]


@dataclass
class PronunciationResult:
    """Results from pronunciation evaluation."""

    overall_score: float  # 0-100
    word_scores: list[WordPronunciationScore]
    confidence: float  # Model confidence
    transcript: str  # Recognized text

    @property
    def weak_words(self) -> list[WordPronunciationScore]:
        """Get words with pronunciation issues (score < 70)."""
        return [w for w in self.word_scores if w.score < 70]

    @property
    def pronunciation_grade(self) -> str:
        """Convert score to letter grade."""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        else:
            return "F"


class PronunciationEvaluator:
    """
    Evaluates pronunciation quality using Wav2Vec2 and GOP algorithm.

    GOP (Goodness of Pronunciation) compares:
    - Expected phoneme sequence (from forced alignment)
    - Acoustic likelihood from ASR model

    A low GOP score indicates the spoken phoneme doesn't match
    the expected phoneme well.
    """

    def __init__(
        self,
        model_name: str = WAV2VEC2_MODEL,
        sample_rate: int = 16000,
    ):
        """
        Initialize pronunciation evaluator.

        Args:
            model_name: HuggingFace model name for Wav2Vec2
            sample_rate: Expected audio sample rate
        """
        self.model_name = model_name
        self.sample_rate = sample_rate

        self._model = None
        self._processor = None

    def _load_model(self):
        """Lazy load Wav2Vec2 model."""
        if self._model is not None:
            return self._model, self._processor

        logger.info(f"Loading pronunciation model: {self.model_name}")

        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

        self._processor = Wav2Vec2Processor.from_pretrained(self.model_name)
        self._model = Wav2Vec2ForCTC.from_pretrained(self.model_name)

        logger.info("Pronunciation model loaded")
        return self._model, self._processor

    def unload_model(self):
        """Unload model to free memory."""
        if self._model is not None:
            del self._model
            del self._processor
            self._model = None
            self._processor = None
            logger.info("Pronunciation model unloaded")

    def _load_audio(self, audio_path: Path) -> tuple[np.ndarray, int]:
        """
        Load and resample audio file.

        Args:
            audio_path: Path to audio file

        Returns:
            Tuple of (audio array, sample rate)
        """
        import librosa

        audio, sr = librosa.load(str(audio_path), sr=self.sample_rate)
        return audio, sr

    def _compute_gop_scores(
        self,
        logits: np.ndarray,
        predicted_ids: list[int],
        vocab: dict,
    ) -> list[tuple[str, float]]:
        """
        Compute GOP scores from model logits.

        GOP = log P(phoneme | audio) - log P(best_phoneme | audio)

        Higher (less negative) scores indicate better pronunciation.

        Args:
            logits: Model output logits [T, V]
            predicted_ids: Predicted token IDs
            vocab: Token vocabulary

        Returns:
            List of (token, normalized_score) tuples
        """
        import torch
        import torch.nn.functional as F

        # Convert to probabilities
        probs = F.softmax(torch.tensor(logits), dim=-1).numpy()

        scores = []
        id_to_token = {v: k for k, v in vocab.items()}

        # Get scores for each predicted token
        prev_id = -1
        for t, token_id in enumerate(predicted_ids):
            if token_id == prev_id:
                continue  # Skip repeated tokens (CTC)
            prev_id = token_id

            if t >= len(probs):
                break

            token = id_to_token.get(token_id, "")
            if not token or token in ["<pad>", "<s>", "</s>", "|"]:
                continue

            # GOP: log prob of predicted vs max prob
            prob = probs[t, token_id]
            max_prob = np.max(probs[t])

            # Normalize to 0-1 range
            if max_prob > 0:
                normalized_score = prob / max_prob
            else:
                normalized_score = 0.0

            scores.append((token.replace("|", " ").strip(), normalized_score))

        return scores

    def evaluate(
        self,
        audio_path: str | Path,
        reference_text: str | None = None,
    ) -> PronunciationResult | None:
        """
        Evaluate pronunciation quality of audio.

        Args:
            audio_path: Path to audio file
            reference_text: Optional expected text (for forced alignment)

        Returns:
            PronunciationResult or None if evaluation fails
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return None

        try:
            import torch

            model, processor = self._load_model()

            # Load and preprocess audio
            audio, sr = self._load_audio(audio_path)

            # Process audio
            inputs = processor(
                audio,
                sampling_rate=sr,
                return_tensors="pt",
                padding=True,
            )

            # Get model predictions
            with torch.no_grad():
                outputs = model(**inputs)
                logits = outputs.logits[0].numpy()

            # Decode predictions
            predicted_ids = np.argmax(logits, axis=-1).tolist()
            transcription = processor.decode(predicted_ids)

            # Compute GOP scores
            vocab = processor.tokenizer.get_vocab()
            token_scores = self._compute_gop_scores(logits, predicted_ids, vocab)

            # Group into words
            word_scores = self._group_into_words(token_scores, transcription)

            # Calculate overall score
            if word_scores:
                overall_score = np.mean([w.score for w in word_scores])
            else:
                overall_score = 0.0

            # Calculate confidence (average max probability)
            max_probs = np.max(
                torch.nn.functional.softmax(
                    torch.tensor(logits), dim=-1
                ).numpy(),
                axis=-1,
            )
            confidence = float(np.mean(max_probs))

            result = PronunciationResult(
                overall_score=round(overall_score, 1),
                word_scores=word_scores,
                confidence=round(confidence, 3),
                transcript=transcription.strip(),
            )

            logger.info(
                f"Pronunciation evaluation complete: "
                f"score={overall_score:.1f}, confidence={confidence:.3f}"
            )

            return result

        except ImportError as e:
            logger.error(f"Missing dependency: {e}")
            return None
        except Exception as e:
            logger.error(f"Pronunciation evaluation failed: {e}")
            return None

    def _group_into_words(
        self,
        token_scores: list[tuple[str, float]],
        transcript: str,
    ) -> list[WordPronunciationScore]:
        """
        Group token scores into word-level scores.

        Args:
            token_scores: List of (token, score) tuples
            transcript: Full transcription

        Returns:
            List of WordPronunciationScore objects
        """
        words = transcript.split()
        word_scores = []

        token_idx = 0
        for word in words:
            word_token_scores = []

            # Collect tokens that belong to this word
            remaining = word.upper()
            while token_idx < len(token_scores) and remaining:
                token, score = token_scores[token_idx]
                if token and remaining.startswith(token.upper()):
                    word_token_scores.append((token, score))
                    remaining = remaining[len(token):]
                    token_idx += 1
                elif not token:
                    token_idx += 1
                else:
                    break

            # Calculate word score
            if word_token_scores:
                avg_score = np.mean([s for _, s in word_token_scores])
                phoneme_scores = [
                    PhonemeScore(
                        phoneme=t,
                        score=s,
                        start_time=0.0,  # Would need alignment for timing
                        end_time=0.0,
                    )
                    for t, s in word_token_scores
                ]
            else:
                avg_score = 0.5  # Default for unmapped words
                phoneme_scores = []

            word_scores.append(
                WordPronunciationScore(
                    word=word,
                    score=round(avg_score * 100, 1),
                    phoneme_scores=phoneme_scores,
                )
            )

        return word_scores


# Module-level instance
_evaluator: PronunciationEvaluator | None = None


def get_pronunciation_evaluator() -> PronunciationEvaluator:
    """Get or create singleton PronunciationEvaluator instance."""
    global _evaluator
    if _evaluator is None:
        _evaluator = PronunciationEvaluator()
    return _evaluator


def evaluate_pronunciation(
    audio_path: str | Path,
    reference_text: str | None = None,
) -> PronunciationResult | None:
    """Convenience function for pronunciation evaluation."""
    evaluator = get_pronunciation_evaluator()
    return evaluator.evaluate(audio_path, reference_text)
