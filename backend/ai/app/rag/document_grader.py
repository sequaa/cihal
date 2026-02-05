"""Document relevance grader for CRAG workflow."""

import logging
import re

from langchain_core.documents import Document

from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)

# Prompt for document relevance grading
GRADER_PROMPT = """당신은 OPIc 평가 관련 문서의 관련성을 판단하는 전문가입니다.

## 작업
검색된 문서가 주어진 평가 쿼리에 관련이 있는지 판단하세요.

## 평가 쿼리
{query}

## 검색된 문서
{document}

## 판단 기준
문서가 다음 중 하나 이상을 포함하면 "relevant"입니다:
- OPIc 평가 기준 또는 등급 설명
- 영어 말하기 점수 평가 방법
- 발음, 유창성, 억양 평가 관련 내용
- OPIc 레벨별 특징 (IL, IM, IH, AL 등)
- 영어 말하기 피드백 또는 개선 팁

## 응답 형식
반드시 다음 중 하나만 응답하세요:
- relevant: 문서가 평가에 도움이 됨
- not_relevant: 문서가 평가와 관련 없음

응답:"""


class DocumentGrader:
    """
    Grades document relevance for CRAG workflow.

    Uses LLM to determine if retrieved documents are relevant
    to the evaluation query.
    """

    def __init__(self, threshold: float = 0.5):
        """
        Initialize document grader.

        Args:
            threshold: Minimum ratio of relevant documents (0-1)
        """
        self.threshold = threshold
        self._model_manager = None

    @property
    def model_manager(self):
        """Get model manager lazily."""
        if self._model_manager is None:
            self._model_manager = get_model_manager()
        return self._model_manager

    def grade_document(self, document: Document, query: str) -> bool:
        """
        Grade a single document's relevance.

        Args:
            document: Document to grade
            query: Search query for context

        Returns:
            True if document is relevant
        """
        prompt = GRADER_PROMPT.format(
            query=query,
            document=document.page_content[:1500],  # Limit content length
        )

        try:
            response = self.model_manager.generate(
                prompt=prompt,
                max_tokens=50,
                temperature=0.1,  # Low temperature for consistent grading
            )

            response_lower = response.lower().strip()

            # Extract relevance from response
            if "not_relevant" in response_lower:
                return False
            elif "relevant" in response_lower:
                return True
            else:
                # Default to relevant if unclear (conservative)
                logger.warning(f"Unclear grading response: {response[:100]}")
                return True

        except Exception as e:
            logger.error(f"Document grading failed: {e}")
            # Default to relevant on error (conservative)
            return True

    def grade_documents(
        self, documents: list[Document], query: str
    ) -> tuple[list[Document], str]:
        """
        Grade multiple documents and filter relevant ones.

        Args:
            documents: List of documents to grade
            query: Search query for context

        Returns:
            Tuple of (relevant_documents, grade_result)
            grade_result is "relevant" if enough documents pass, else "not_relevant"
        """
        if not documents:
            return [], "not_relevant"

        relevant_docs = []

        for doc in documents:
            if self.grade_document(doc, query):
                relevant_docs.append(doc)

        # Calculate relevance ratio
        ratio = len(relevant_docs) / len(documents)

        if ratio >= self.threshold:
            grade_result = "relevant"
            logger.info(
                f"Document grading: {len(relevant_docs)}/{len(documents)} relevant "
                f"(ratio={ratio:.2f}, threshold={self.threshold})"
            )
        else:
            grade_result = "not_relevant"
            logger.info(
                f"Document grading: {len(relevant_docs)}/{len(documents)} relevant "
                f"(ratio={ratio:.2f} < threshold={self.threshold})"
            )

        return relevant_docs, grade_result

    def quick_grade(self, documents: list[Document], query: str) -> str:
        """
        Quick relevance check using keyword matching (no LLM).

        Useful for fast pre-filtering before LLM grading.

        Args:
            documents: Documents to check
            query: Search query

        Returns:
            "relevant" or "not_relevant"
        """
        # OPIc evaluation related keywords
        keywords = [
            "opic", "오픽", "평가", "등급", "레벨",
            "발음", "pronunciation", "유창", "fluency",
            "억양", "intonation", "문법", "grammar",
            "il", "im", "ih", "al", "intermediate", "advanced",
            "말하기", "speaking", "피드백", "feedback",
        ]

        keyword_pattern = "|".join(keywords)

        relevant_count = 0
        for doc in documents:
            content_lower = doc.page_content.lower()
            if re.search(keyword_pattern, content_lower):
                relevant_count += 1

        ratio = relevant_count / len(documents) if documents else 0

        return "relevant" if ratio >= self.threshold else "not_relevant"


# Module-level instance
_grader: DocumentGrader | None = None


def get_document_grader() -> DocumentGrader:
    """Get or create singleton DocumentGrader instance."""
    global _grader
    if _grader is None:
        _grader = DocumentGrader()
    return _grader


def grade_documents(
    documents: list[Document], query: str
) -> tuple[list[Document], str]:
    """Convenience function for document grading."""
    grader = get_document_grader()
    return grader.grade_documents(documents, query)
