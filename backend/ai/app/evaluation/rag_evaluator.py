"""RAG + LLM integrated evaluation for OPIc assessment."""

import json
import logging
import re
import statistics
from dataclasses import dataclass
from typing import Any

from langchain_core.documents import Document

from app.orchestrator import get_model_manager
from app.rag.langgraph_crag import run_crag_retrieval
from app.rag.chain import format_docs
from app.evaluation.scorer import OPICGrade
from app.evaluation.ensemble import GRADE_ORDER

logger = logging.getLogger(__name__)

# OPIc grade ordering for validation
VALID_GRADES = {"NL", "NM", "NH", "IL", "IM1", "IM2", "IM3", "IH", "AL"}

# Evaluation prompt with RAG context
EVALUATION_PROMPT = """당신은 OPIc 전문 평가자입니다.

## 학습자 답변 분석 결과

### 질문
{question}

### 답변 텍스트
{transcript}

### 음성 분석 지표
- 발음 점수: {pronunciation_score}/100
- 유창성: WPM={wpm}, 필러 단어={fillers}개, 긴 멈춤={pauses}회
- 억양/리듬: 억양 점수={intonation_score}/100

## OPIc 평가 기준 (RAG 참조)
{rag_context}

## 평가 요청
위 분석 결과와 OPIc 기준을 바탕으로 다음을 평가하세요.
목표 등급: {target_level}

각 항목을 0-100 점수로 평가하세요:
1. 발음 (pronunciation): 개별 음소, 단어의 정확한 발음
2. 유창성 (fluency): 자연스러운 속도, 적절한 멈춤, 필러 단어 최소화
3. 문법 (grammar): 문법 정확성, 복잡한 구조 사용
4. 내용 (content): 질문에 대한 답변의 적절성과 풍부함
5. 구조 (structure): 답변의 논리적 구성 (도입-본론-결론)

예상 등급은 다음 중 하나: NL, NM, NH, IL, IM1, IM2, IM3, IH, AL

반드시 아래 JSON 형식으로만 응답하세요:
```json
{{
    "scores": {{
        "pronunciation": 75,
        "fluency": 70,
        "grammar": 65,
        "content": 80,
        "structure": 75
    }},
    "grade": "IH",
    "feedback": "발음이 전반적으로 명확하고...",
    "strengths": ["명확한 발음", "풍부한 내용"],
    "weaknesses": ["문법 오류 일부 존재"],
    "tips": ["IM3 이상을 위해 복잡한 문장 구조 연습 필요"]
}}
```"""


@dataclass
class RAGEvaluationResult:
    """Result from RAG-based evaluation."""

    scores: dict[str, float]
    grade: OPICGrade
    feedback: str
    strengths: list[str]
    weaknesses: list[str]
    tips: list[str]
    rag_documents: list[Document]
    confidence: float
    is_ensemble: bool = False

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "scores": self.scores,
            "grade": self.grade,
            "feedback": self.feedback,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "tips": self.tips,
            "confidence": round(self.confidence, 2),
            "is_ensemble": self.is_ensemble,
            "rag_document_count": len(self.rag_documents),
        }


class RAGEvaluator:
    """
    RAG + LLM integrated OPIc evaluator.

    Uses CRAG workflow to retrieve relevant evaluation criteria,
    then applies LLM for comprehensive assessment.
    """

    def __init__(self, temperature: float = 0.3):
        """
        Initialize RAG evaluator.

        Args:
            temperature: LLM temperature for evaluation
        """
        self.temperature = temperature
        self._model_manager = None

    @property
    def model_manager(self):
        """Get model manager lazily."""
        if self._model_manager is None:
            self._model_manager = get_model_manager()
        return self._model_manager

    def _extract_speech_metrics(self, speech_analysis: dict) -> dict:
        """Extract metrics from speech analysis dict."""
        metrics = {
            "pronunciation_score": 50,
            "wpm": 0,
            "fillers": 0,
            "pauses": 0,
            "intonation_score": 50,
        }

        # Pronunciation
        if "pronunciation" in speech_analysis and speech_analysis["pronunciation"]:
            pron = speech_analysis["pronunciation"]
            metrics["pronunciation_score"] = pron.get("overall_score", 50)

        # Fluency
        if "fluency" in speech_analysis and speech_analysis["fluency"]:
            fluency = speech_analysis["fluency"]
            metrics["wpm"] = fluency.get("wpm", 0)
            metrics["fillers"] = fluency.get("filler_count", 0)
            metrics["pauses"] = fluency.get("pause_count", 0)

        # Prosody
        if "prosody" in speech_analysis and speech_analysis["prosody"]:
            prosody = speech_analysis["prosody"]
            metrics["intonation_score"] = prosody.get("intonation_score", 50)

        return metrics

    def _parse_evaluation_response(self, response: str) -> dict | None:
        """Parse JSON from LLM response."""
        # Try to extract JSON from response
        json_match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try finding raw JSON
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                return None

        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse evaluation JSON: {e}")
            return None

    def _validate_grade(self, grade: str) -> OPICGrade:
        """Validate and normalize grade."""
        grade_upper = grade.upper().strip()
        if grade_upper in VALID_GRADES:
            return grade_upper
        # Default fallback
        return "IM2"

    def evaluate(
        self,
        transcript: str,
        question: str,
        speech_analysis: dict,
        target_level: str = "IH",
    ) -> RAGEvaluationResult:
        """
        Perform RAG-based evaluation.

        Args:
            transcript: Transcribed speech text
            question: OPIc question
            speech_analysis: Speech analysis results
            target_level: Target OPIc level

        Returns:
            RAGEvaluationResult
        """
        # Step 1: Run CRAG to get relevant documents
        query = f"OPIc {target_level} 평가 기준 {question[:50]}"
        crag_state = run_crag_retrieval(
            query=query,
            question=question,
            target_level=target_level,
            speech_analysis=speech_analysis,
        )

        documents = crag_state.get("documents", [])
        rag_context = format_docs(documents) if documents else "평가 기준 문서를 찾지 못했습니다."

        # Step 2: Extract speech metrics
        metrics = self._extract_speech_metrics(speech_analysis)

        # Step 3: Build evaluation prompt
        prompt = EVALUATION_PROMPT.format(
            question=question,
            transcript=transcript,
            pronunciation_score=metrics["pronunciation_score"],
            wpm=metrics["wpm"],
            fillers=metrics["fillers"],
            pauses=metrics["pauses"],
            intonation_score=metrics["intonation_score"],
            rag_context=rag_context,
            target_level=target_level,
        )

        # Step 4: Generate evaluation
        logger.info("Generating RAG-based evaluation...")

        response = self.model_manager.generate(
            prompt=prompt,
            max_tokens=1024,
            temperature=self.temperature,
        )

        # Step 5: Parse response
        parsed = self._parse_evaluation_response(response)

        if parsed is None:
            logger.warning("Failed to parse evaluation, using defaults")
            return self._create_fallback_result(transcript, documents)

        # Validate and extract fields
        scores = parsed.get("scores", {})
        grade = self._validate_grade(parsed.get("grade", "IM2"))

        return RAGEvaluationResult(
            scores={
                "pronunciation": scores.get("pronunciation", 50),
                "fluency": scores.get("fluency", 50),
                "grammar": scores.get("grammar", 50),
                "content": scores.get("content", 50),
                "structure": scores.get("structure", 50),
            },
            grade=grade,
            feedback=parsed.get("feedback", "평가를 완료했습니다."),
            strengths=parsed.get("strengths", []),
            weaknesses=parsed.get("weaknesses", []),
            tips=parsed.get("tips", []),
            rag_documents=documents,
            confidence=0.7,  # Single evaluation confidence
            is_ensemble=False,
        )

    def _create_fallback_result(
        self, transcript: str, documents: list[Document]
    ) -> RAGEvaluationResult:
        """Create fallback result when parsing fails."""
        return RAGEvaluationResult(
            scores={
                "pronunciation": 50,
                "fluency": 50,
                "grammar": 50,
                "content": 50,
                "structure": 50,
            },
            grade="IM2",
            feedback="평가 분석에 실패했습니다. 다시 시도해 주세요.",
            strengths=[],
            weaknesses=[],
            tips=["평가를 다시 시도해 주세요."],
            rag_documents=documents,
            confidence=0.3,
            is_ensemble=False,
        )


class RAGEnsembleEvaluator:
    """
    Ensemble evaluator for consistent RAG-based evaluation.

    Runs multiple evaluations with different temperatures
    and aggregates results for higher reliability.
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
            temperatures: Temperature for each evaluation
        """
        self.n_evaluations = n_evaluations
        self.temperatures = temperatures or [0.3, 0.5, 0.7]

        # Ensure enough temperatures
        while len(self.temperatures) < n_evaluations:
            self.temperatures.append(0.5)

        self._evaluators: list[RAGEvaluator] = []

    def _get_evaluators(self) -> list[RAGEvaluator]:
        """Get or create evaluators with different temperatures."""
        if not self._evaluators:
            self._evaluators = [
                RAGEvaluator(temperature=temp)
                for temp in self.temperatures[:self.n_evaluations]
            ]
        return self._evaluators

    def _aggregate_scores(
        self, results: list[RAGEvaluationResult]
    ) -> dict[str, float]:
        """Aggregate scores using median."""
        all_scores = [r.scores for r in results]

        aggregated = {}
        for key in ["pronunciation", "fluency", "grammar", "content", "structure"]:
            values = [s.get(key, 50) for s in all_scores]
            aggregated[key] = statistics.median(values)

        return aggregated

    def _majority_vote_grade(
        self, results: list[RAGEvaluationResult]
    ) -> tuple[OPICGrade, float]:
        """Get majority vote grade and agreement ratio."""
        grades = [r.grade for r in results]

        # Count occurrences
        from collections import Counter
        counter = Counter(grades)
        most_common = counter.most_common(1)[0]

        grade = most_common[0]
        agreement = most_common[1] / len(grades)

        # If no majority, use median grade
        if agreement < 0.5:
            grade_indices = [GRADE_ORDER.index(g) for g in grades]
            median_idx = int(statistics.median(grade_indices))
            grade = GRADE_ORDER[median_idx]

        return grade, agreement

    def _select_best_feedback(
        self, results: list[RAGEvaluationResult], final_grade: OPICGrade
    ) -> tuple[str, list[str], list[str], list[str]]:
        """Select feedback from result matching final grade."""
        # Prefer result with matching grade
        for r in results:
            if r.grade == final_grade:
                return r.feedback, r.strengths, r.weaknesses, r.tips

        # Fallback to first result
        r = results[0]
        return r.feedback, r.strengths, r.weaknesses, r.tips

    def evaluate(
        self,
        transcript: str,
        question: str,
        speech_analysis: dict,
        target_level: str = "IH",
    ) -> RAGEvaluationResult:
        """
        Perform ensemble RAG evaluation.

        Args:
            transcript: Transcribed speech text
            question: OPIc question
            speech_analysis: Speech analysis results
            target_level: Target OPIc level

        Returns:
            Aggregated RAGEvaluationResult
        """
        evaluators = self._get_evaluators()
        results: list[RAGEvaluationResult] = []

        logger.info(f"Running ensemble evaluation with {self.n_evaluations} evaluators")

        for i, evaluator in enumerate(evaluators):
            try:
                result = evaluator.evaluate(
                    transcript=transcript,
                    question=question,
                    speech_analysis=speech_analysis,
                    target_level=target_level,
                )
                results.append(result)
                logger.debug(f"Evaluation {i+1}: grade={result.grade}")
            except Exception as e:
                logger.warning(f"Evaluation {i+1} failed: {e}")

        if not results:
            logger.error("All evaluations failed")
            return RAGEvaluator()._create_fallback_result(transcript, [])

        # Aggregate results
        aggregated_scores = self._aggregate_scores(results)
        final_grade, agreement = self._majority_vote_grade(results)
        feedback, strengths, weaknesses, tips = self._select_best_feedback(
            results, final_grade
        )

        # Calculate confidence based on agreement
        confidence = 0.5 + 0.5 * agreement

        # Use documents from first successful result
        documents = results[0].rag_documents

        result = RAGEvaluationResult(
            scores=aggregated_scores,
            grade=final_grade,
            feedback=feedback,
            strengths=strengths,
            weaknesses=weaknesses,
            tips=tips,
            rag_documents=documents,
            confidence=confidence,
            is_ensemble=True,
        )

        logger.info(
            f"Ensemble result: grade={final_grade}, "
            f"agreement={agreement:.2f}, confidence={confidence:.2f}"
        )

        return result


# Module-level instances
_evaluator: RAGEvaluator | None = None
_ensemble_evaluator: RAGEnsembleEvaluator | None = None


def get_rag_evaluator() -> RAGEvaluator:
    """Get or create singleton RAGEvaluator instance."""
    global _evaluator
    if _evaluator is None:
        _evaluator = RAGEvaluator()
    return _evaluator


def get_rag_ensemble_evaluator() -> RAGEnsembleEvaluator:
    """Get or create singleton RAGEnsembleEvaluator instance."""
    global _ensemble_evaluator
    if _ensemble_evaluator is None:
        _ensemble_evaluator = RAGEnsembleEvaluator()
    return _ensemble_evaluator


def evaluate_with_rag(
    transcript: str,
    question: str,
    speech_analysis: dict,
    target_level: str = "IH",
    use_ensemble: bool = False,
) -> RAGEvaluationResult:
    """
    Convenience function for RAG-based evaluation.

    Args:
        transcript: Transcribed speech text
        question: OPIc question
        speech_analysis: Speech analysis results
        target_level: Target OPIc level
        use_ensemble: Whether to use ensemble evaluation

    Returns:
        RAGEvaluationResult
    """
    if use_ensemble:
        evaluator = get_rag_ensemble_evaluator()
    else:
        evaluator = get_rag_evaluator()

    return evaluator.evaluate(
        transcript=transcript,
        question=question,
        speech_analysis=speech_analysis,
        target_level=target_level,
    )
