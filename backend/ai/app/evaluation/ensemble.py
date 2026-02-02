"""Ensemble evaluation for consistent LLM-based grading."""

import logging
import statistics
from collections import Counter
from dataclasses import dataclass

from app.evaluation.scorer import GradeResult, OPICGrade
from app.evaluation.feedback_generator import FeedbackGenerator, FeedbackResult

logger = logging.getLogger(__name__)

# Grade ordering for median calculation
GRADE_ORDER: list[OPICGrade] = [
    "NL", "NM", "NH", "IL", "IM1", "IM2", "IM3", "IH", "AL"
]
GRADE_TO_INDEX = {g: i for i, g in enumerate(GRADE_ORDER)}
INDEX_TO_GRADE = {i: g for i, g in enumerate(GRADE_ORDER)}


@dataclass
class EnsembleResult:
    """Result from ensemble evaluation."""

    final_grade: OPICGrade
    confidence: float
    individual_grades: list[OPICGrade]
    agreement_ratio: float  # How many evaluations agreed
    feedback: str
    scores: dict

    @property
    def is_reliable(self) -> bool:
        """Check if result is reliable (high agreement)."""
        return self.agreement_ratio >= 0.5

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "final_grade": self.final_grade,
            "confidence": round(self.confidence, 2),
            "individual_grades": self.individual_grades,
            "agreement_ratio": round(self.agreement_ratio, 2),
            "is_reliable": self.is_reliable,
            "feedback": self.feedback,
            "scores": self.scores,
        }


class EnsembleEvaluator:
    """
    Ensemble evaluator that runs multiple evaluations for consistency.

    Addresses LLM evaluation variance by:
    1. Running N evaluations with different temperatures
    2. Taking majority vote or median for final grade
    3. Reporting confidence based on agreement
    """

    def __init__(
        self,
        n_evaluations: int = 3,
        temperatures: list[float] | None = None,
    ):
        """
        Initialize ensemble evaluator.

        Args:
            n_evaluations: Number of evaluations to run
            temperatures: List of temperatures for each evaluation
        """
        self.n_evaluations = n_evaluations
        self.temperatures = temperatures or [0.3, 0.5, 0.7]

        # Ensure we have enough temperatures
        while len(self.temperatures) < n_evaluations:
            self.temperatures.append(0.5)

        self._feedback_generators: list[FeedbackGenerator] = []

    def _get_generators(self) -> list[FeedbackGenerator]:
        """Get or create feedback generators with different temperatures."""
        if not self._feedback_generators:
            self._feedback_generators = [
                FeedbackGenerator(temperature=temp)
                for temp in self.temperatures[:self.n_evaluations]
            ]
        return self._feedback_generators

    def _majority_vote(self, grades: list[OPICGrade]) -> OPICGrade:
        """
        Get majority vote from grades.

        Falls back to median if no clear majority.
        """
        counter = Counter(grades)
        most_common = counter.most_common(1)

        if most_common:
            grade, count = most_common[0]
            # If majority (>50%), use that
            if count > len(grades) / 2:
                return grade

        # No clear majority, use median
        return self._median_grade(grades)

    def _median_grade(self, grades: list[OPICGrade]) -> OPICGrade:
        """Get median grade."""
        indices = [GRADE_TO_INDEX[g] for g in grades]
        median_index = int(statistics.median(indices))
        return INDEX_TO_GRADE[median_index]

    def _calculate_agreement(self, grades: list[OPICGrade]) -> float:
        """Calculate agreement ratio (0-1)."""
        if not grades:
            return 0.0

        counter = Counter(grades)
        most_common_count = counter.most_common(1)[0][1]
        return most_common_count / len(grades)

    def evaluate(
        self,
        grade_result: GradeResult,
        transcript: str,
        question: str,
        target_level: str = "IH",
        rag_context: str = "",
    ) -> EnsembleResult:
        """
        Run ensemble evaluation.

        Args:
            grade_result: Initial grade result from scorer
            transcript: Student's response transcript
            question: OPIc question
            target_level: Target level
            rag_context: RAG context for feedback

        Returns:
            EnsembleResult with final grade and confidence
        """
        generators = self._get_generators()
        individual_results: list[FeedbackResult] = []

        logger.info(f"Running ensemble evaluation with {self.n_evaluations} runs")

        # Run multiple evaluations
        for i, generator in enumerate(generators[:self.n_evaluations]):
            try:
                result = generator.generate(
                    grade_result=grade_result,
                    transcript=transcript,
                    question=question,
                    target_level=target_level,
                    rag_context=rag_context,
                )
                individual_results.append(result)
                logger.debug(f"Evaluation {i+1}: grade={result.grade}")
            except Exception as e:
                logger.warning(f"Evaluation {i+1} failed: {e}")

        if not individual_results:
            # Fallback to scorer's grade if all evaluations failed
            logger.warning("All evaluations failed, using scorer's grade")
            return EnsembleResult(
                final_grade=grade_result.grade,
                confidence=grade_result.confidence * 0.5,  # Lower confidence
                individual_grades=[grade_result.grade],
                agreement_ratio=1.0,
                feedback="Evaluation temporarily unavailable. Please try again.",
                scores=grade_result.scores.to_dict(),
            )

        # Collect grades
        individual_grades = [r.grade for r in individual_results]

        # Determine final grade
        final_grade = self._majority_vote(individual_grades)

        # Calculate agreement
        agreement_ratio = self._calculate_agreement(individual_grades)

        # Calculate confidence
        # Base confidence from scorer, adjusted by agreement
        base_confidence = grade_result.confidence
        ensemble_confidence = base_confidence * (0.7 + 0.3 * agreement_ratio)

        # Select best feedback (from evaluation matching final grade, or first)
        best_feedback = individual_results[0].feedback
        for result in individual_results:
            if result.grade == final_grade:
                best_feedback = result.feedback
                break

        result = EnsembleResult(
            final_grade=final_grade,
            confidence=ensemble_confidence,
            individual_grades=individual_grades,
            agreement_ratio=agreement_ratio,
            feedback=best_feedback,
            scores=grade_result.scores.to_dict(),
        )

        logger.info(
            f"Ensemble result: grade={final_grade}, "
            f"agreement={agreement_ratio:.2f}, confidence={ensemble_confidence:.2f}"
        )

        return result

    def evaluate_single(
        self,
        grade_result: GradeResult,
        transcript: str,
        question: str,
        target_level: str = "IH",
        rag_context: str = "",
    ) -> EnsembleResult:
        """
        Run single evaluation (faster, less reliable).

        Use this for real-time feedback during practice.
        """
        generator = self._get_generators()[0]

        result = generator.generate(
            grade_result=grade_result,
            transcript=transcript,
            question=question,
            target_level=target_level,
            rag_context=rag_context,
        )

        return EnsembleResult(
            final_grade=result.grade,
            confidence=grade_result.confidence,
            individual_grades=[result.grade],
            agreement_ratio=1.0,
            feedback=result.feedback,
            scores=result.scores,
        )


# Module-level instance
_evaluator: EnsembleEvaluator | None = None


def get_ensemble_evaluator() -> EnsembleEvaluator:
    """Get or create singleton EnsembleEvaluator instance."""
    global _evaluator
    if _evaluator is None:
        _evaluator = EnsembleEvaluator()
    return _evaluator


def ensemble_evaluate(
    grade_result: GradeResult,
    transcript: str,
    question: str,
    target_level: str = "IH",
    rag_context: str = "",
) -> EnsembleResult:
    """Convenience function for ensemble evaluation."""
    evaluator = get_ensemble_evaluator()
    return evaluator.evaluate(
        grade_result, transcript, question, target_level, rag_context
    )
