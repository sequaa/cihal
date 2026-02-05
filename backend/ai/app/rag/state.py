"""LangGraph state definitions for CRAG-based evaluation workflow."""

from typing import TypedDict

from langchain_core.documents import Document


class SpeechAnalysisDict(TypedDict, total=False):
    """Speech analysis results in dictionary form."""

    transcript: str
    pronunciation: dict | None
    fluency: dict | None
    prosody: dict | None


class EvaluationScores(TypedDict):
    """Structured evaluation scores."""

    pronunciation: float
    fluency: float
    grammar: float
    content: float
    structure: float


class EvaluationOutput(TypedDict):
    """Complete evaluation output."""

    scores: EvaluationScores
    grade: str  # NL ~ AL
    feedback: str
    strengths: list[str]
    weaknesses: list[str]
    tips: list[str]


class EvaluationState(TypedDict, total=False):
    """
    State for CRAG-based OPIc evaluation workflow.

    This state flows through the LangGraph:
    retrieve -> grade_documents -> [conditional] -> evaluate/transform_query
    """

    # Input fields
    transcript: str
    question: str
    speech_analysis: SpeechAnalysisDict
    target_level: str

    # RAG fields
    query: str  # Current search query
    documents: list[Document]
    grade_result: str  # "relevant" | "not_relevant"
    retry_count: int

    # Output fields
    evaluation: EvaluationOutput | None
    error: str | None


def create_initial_state(
    transcript: str,
    question: str,
    speech_analysis: dict,
    target_level: str = "IH",
) -> EvaluationState:
    """
    Create initial state for evaluation workflow.

    Args:
        transcript: STT transcription of user's response
        question: OPIc question being answered
        speech_analysis: Speech analysis results dict
        target_level: Target OPIc level

    Returns:
        Initial EvaluationState
    """
    # Build search query from question and target level
    query = f"OPIc {target_level} 평가 기준 {question}"

    return EvaluationState(
        transcript=transcript,
        question=question,
        speech_analysis=speech_analysis,
        target_level=target_level,
        query=query,
        documents=[],
        grade_result="",
        retry_count=0,
        evaluation=None,
        error=None,
    )
