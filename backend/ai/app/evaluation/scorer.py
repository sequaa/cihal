"""Score normalization and OPIc grade mapping."""

import logging
from dataclasses import dataclass
from typing import Literal

from app.speech.analyzer import SpeechAnalysisResult

logger = logging.getLogger(__name__)

# OPIc grade levels (from lowest to highest)
OPICGrade = Literal["NL", "NM", "NH", "IL", "IM1", "IM2", "IM3", "IH", "AL"]

# Rubric thresholds for each grade
# Based on OPIc evaluation criteria
GRADE_RUBRIC: dict[OPICGrade, dict[str, float]] = {
    "AL": {"pronunciation": 90, "fluency": 85, "intonation": 80},
    "IH": {"pronunciation": 80, "fluency": 75, "intonation": 70},
    "IM3": {"pronunciation": 70, "fluency": 65, "intonation": 60},
    "IM2": {"pronunciation": 60, "fluency": 55, "intonation": 50},
    "IM1": {"pronunciation": 50, "fluency": 45, "intonation": 40},
    "IL": {"pronunciation": 40, "fluency": 35, "intonation": 30},
    "NH": {"pronunciation": 30, "fluency": 25, "intonation": 25},
    "NM": {"pronunciation": 20, "fluency": 15, "intonation": 15},
    "NL": {"pronunciation": 0, "fluency": 0, "intonation": 0},
}

# Grade descriptions for feedback
GRADE_DESCRIPTIONS: dict[OPICGrade, str] = {
    "AL": "Advanced Low - Near-native level with minor errors",
    "IH": "Intermediate High - Confident with complex topics",
    "IM3": "Intermediate Mid 3 - Good flow with occasional hesitation",
    "IM2": "Intermediate Mid 2 - Adequate communication with some errors",
    "IM1": "Intermediate Mid 1 - Basic communication with frequent pauses",
    "IL": "Intermediate Low - Limited but functional communication",
    "NH": "Novice High - Simple phrases and memorized expressions",
    "NM": "Novice Mid - Very basic words and phrases",
    "NL": "Novice Low - Minimal communication ability",
}


@dataclass
class NormalizedScores:
    """Normalized scores (0-100) for each evaluation dimension."""

    pronunciation: float
    fluency: float
    intonation: float

    @property
    def average(self) -> float:
        """Simple average of all scores."""
        return (self.pronunciation + self.fluency + self.intonation) / 3

    @property
    def weighted_average(self) -> float:
        """Weighted average matching OPIc criteria."""
        return (
            self.pronunciation * 0.35
            + self.fluency * 0.35
            + self.intonation * 0.30
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "pronunciation": round(self.pronunciation, 1),
            "fluency": round(self.fluency, 1),
            "intonation": round(self.intonation, 1),
            "average": round(self.average, 1),
            "weighted_average": round(self.weighted_average, 1),
        }


@dataclass
class GradeResult:
    """Result of grade prediction."""

    grade: OPICGrade
    confidence: float  # 0-1
    scores: NormalizedScores
    description: str
    strengths: list[str]
    weaknesses: list[str]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "grade": self.grade,
            "confidence": round(self.confidence, 2),
            "scores": self.scores.to_dict(),
            "description": self.description,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
        }


class Scorer:
    """
    Normalizes speech analysis scores and maps to OPIc grades.

    Separates scoring logic from LLM evaluation to ensure:
    1. Consistent, deterministic scoring
    2. Transparent grade criteria
    3. LLM focuses on explanation, not scoring
    """

    def __init__(self, rubric: dict | None = None):
        """
        Initialize scorer.

        Args:
            rubric: Custom grade rubric (optional)
        """
        self.rubric = rubric or GRADE_RUBRIC

    def normalize_scores(
        self, analysis: SpeechAnalysisResult
    ) -> NormalizedScores:
        """
        Normalize raw analysis scores to 0-100 scale.

        Args:
            analysis: SpeechAnalysisResult from speech analyzer

        Returns:
            NormalizedScores object
        """
        # Pronunciation score (already 0-100 from GOP)
        pronunciation = 50.0  # Default
        if analysis.pronunciation:
            pronunciation = analysis.pronunciation.overall_score

        # Fluency score (from fluency metrics)
        fluency = 50.0  # Default
        if analysis.fluency:
            fluency = analysis.fluency.fluency_score

        # Intonation score (from prosody)
        intonation = 50.0  # Default
        if analysis.prosody:
            intonation = analysis.prosody.intonation_score

        return NormalizedScores(
            pronunciation=min(100, max(0, pronunciation)),
            fluency=min(100, max(0, fluency)),
            intonation=min(100, max(0, intonation)),
        )

    def predict_grade(self, scores: NormalizedScores) -> OPICGrade:
        """
        Predict OPIc grade based on normalized scores.

        Uses threshold-based matching against rubric.

        Args:
            scores: NormalizedScores object

        Returns:
            Predicted OPIc grade
        """
        # Check grades from highest to lowest
        grade_order: list[OPICGrade] = [
            "AL", "IH", "IM3", "IM2", "IM1", "IL", "NH", "NM", "NL"
        ]

        for grade in grade_order:
            thresholds = self.rubric[grade]

            # Check if all scores meet threshold
            if (
                scores.pronunciation >= thresholds["pronunciation"]
                and scores.fluency >= thresholds["fluency"]
                and scores.intonation >= thresholds["intonation"]
            ):
                return grade

        return "NL"  # Lowest grade as fallback

    def calculate_confidence(
        self, scores: NormalizedScores, predicted_grade: OPICGrade
    ) -> float:
        """
        Calculate confidence in grade prediction.

        Based on how far scores are from threshold boundaries.

        Args:
            scores: NormalizedScores
            predicted_grade: Predicted grade

        Returns:
            Confidence score (0-1)
        """
        thresholds = self.rubric[predicted_grade]

        # Calculate margin from thresholds
        margins = [
            (scores.pronunciation - thresholds["pronunciation"]) / 100,
            (scores.fluency - thresholds["fluency"]) / 100,
            (scores.intonation - thresholds["intonation"]) / 100,
        ]

        # Average margin, clamped to 0-1
        avg_margin = sum(margins) / len(margins)

        # Transform to confidence (larger margin = higher confidence)
        confidence = min(1.0, max(0.3, 0.5 + avg_margin * 2))

        return confidence

    def identify_strengths_weaknesses(
        self, scores: NormalizedScores
    ) -> tuple[list[str], list[str]]:
        """
        Identify areas of strength and weakness.

        Args:
            scores: NormalizedScores

        Returns:
            Tuple of (strengths, weaknesses) lists
        """
        strengths = []
        weaknesses = []

        # Pronunciation
        if scores.pronunciation >= 80:
            strengths.append("Clear pronunciation")
        elif scores.pronunciation < 60:
            weaknesses.append("Pronunciation needs improvement")

        # Fluency
        if scores.fluency >= 80:
            strengths.append("Natural speaking pace")
        elif scores.fluency < 60:
            weaknesses.append("Work on speaking fluency")

        # Intonation
        if scores.intonation >= 80:
            strengths.append("Good pitch variation")
        elif scores.intonation < 60:
            weaknesses.append("Practice intonation patterns")

        return strengths, weaknesses

    def evaluate(self, analysis: SpeechAnalysisResult) -> GradeResult:
        """
        Complete evaluation: normalize, predict grade, analyze.

        Args:
            analysis: SpeechAnalysisResult from speech analyzer

        Returns:
            GradeResult with grade, scores, and analysis
        """
        # Step 1: Normalize scores
        scores = self.normalize_scores(analysis)

        # Step 2: Predict grade
        grade = self.predict_grade(scores)

        # Step 3: Calculate confidence
        confidence = self.calculate_confidence(scores, grade)

        # Step 4: Identify strengths/weaknesses
        strengths, weaknesses = self.identify_strengths_weaknesses(scores)

        # Step 5: Get grade description
        description = GRADE_DESCRIPTIONS.get(grade, "")

        result = GradeResult(
            grade=grade,
            confidence=confidence,
            scores=scores,
            description=description,
            strengths=strengths,
            weaknesses=weaknesses,
        )

        logger.info(
            f"Evaluation complete: grade={grade}, "
            f"confidence={confidence:.2f}, scores={scores.to_dict()}"
        )

        return result


# Module-level instance
_scorer: Scorer | None = None


def get_scorer() -> Scorer:
    """Get or create singleton Scorer instance."""
    global _scorer
    if _scorer is None:
        _scorer = Scorer()
    return _scorer


def evaluate_speech(analysis: SpeechAnalysisResult) -> GradeResult:
    """Convenience function for speech evaluation."""
    scorer = get_scorer()
    return scorer.evaluate(analysis)
