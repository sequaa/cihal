"""Query transformation for CRAG workflow."""

import logging

from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)

# Prompt for query rewriting
TRANSFORM_PROMPT = """당신은 검색 쿼리 최적화 전문가입니다.

## 작업
OPIc 평가 관련 정보를 검색하기 위한 쿼리를 개선하세요.
현재 쿼리로는 관련 문서를 찾지 못했습니다.

## 현재 쿼리
{query}

## 평가 대상 질문
{question}

## 목표 등급
{target_level}

## 지침
1. OPIc 평가 기준, 점수 체계, 피드백 관련 문서를 찾을 수 있도록 쿼리를 수정하세요.
2. 다양한 관련 키워드를 포함하세요 (발음, 유창성, 억양, 문법 등).
3. 한국어와 영어 키워드를 적절히 섞으세요.
4. 새로운 쿼리만 출력하세요 (설명 없이).

새로운 쿼리:"""

# Alternative query templates for fallback
QUERY_TEMPLATES = [
    "OPIc {level} 등급 발음 유창성 평가 기준 tips",
    "{level} speaking evaluation criteria pronunciation fluency",
    "오픽 {level} 고득점 전략 피드백 발음 억양",
    "intermediate high advanced speaking assessment rubric",
]


class QueryTransformer:
    """
    Transforms search queries for better retrieval in CRAG workflow.

    When initial retrieval fails to find relevant documents,
    this transformer rewrites the query for better results.
    """

    def __init__(self, max_retries: int = 2):
        """
        Initialize query transformer.

        Args:
            max_retries: Maximum number of query transformations
        """
        self.max_retries = max_retries
        self._model_manager = None
        self._template_index = 0

    @property
    def model_manager(self):
        """Get model manager lazily."""
        if self._model_manager is None:
            self._model_manager = get_model_manager()
        return self._model_manager

    def transform(
        self,
        query: str,
        question: str,
        target_level: str,
        retry_count: int = 0,
    ) -> str:
        """
        Transform query for better retrieval.

        Args:
            query: Current search query
            question: OPIc question being evaluated
            target_level: Target OPIc level
            retry_count: Current retry count

        Returns:
            Transformed query string
        """
        # First retry: use LLM to rewrite
        if retry_count == 0:
            return self._llm_transform(query, question, target_level)

        # Subsequent retries: use template fallback
        return self._template_transform(target_level, retry_count)

    def _llm_transform(
        self, query: str, question: str, target_level: str
    ) -> str:
        """Use LLM to rewrite query."""
        prompt = TRANSFORM_PROMPT.format(
            query=query,
            question=question,
            target_level=target_level,
        )

        try:
            response = self.model_manager.generate(
                prompt=prompt,
                max_tokens=100,
                temperature=0.3,
            )

            # Extract just the query from response
            new_query = response.strip()

            # Remove any prefix like "새로운 쿼리:" if present
            if ":" in new_query:
                new_query = new_query.split(":", 1)[-1].strip()

            # Ensure query is not empty
            if new_query and len(new_query) > 5:
                logger.info(f"Query transformed: '{query}' -> '{new_query}'")
                return new_query

        except Exception as e:
            logger.warning(f"LLM query transform failed: {e}")

        # Fallback to template
        return self._template_transform(target_level, 0)

    def _template_transform(self, target_level: str, retry_count: int) -> str:
        """Use predefined templates for query."""
        template_idx = retry_count % len(QUERY_TEMPLATES)
        template = QUERY_TEMPLATES[template_idx]

        new_query = template.format(level=target_level)
        logger.info(f"Using template query: '{new_query}'")

        return new_query

    def should_retry(self, retry_count: int) -> bool:
        """
        Check if another retry is allowed.

        Args:
            retry_count: Current retry count

        Returns:
            True if retry is allowed
        """
        return retry_count < self.max_retries


# Module-level instance
_transformer: QueryTransformer | None = None


def get_query_transformer() -> QueryTransformer:
    """Get or create singleton QueryTransformer instance."""
    global _transformer
    if _transformer is None:
        _transformer = QueryTransformer()
    return _transformer


def transform_query(
    query: str,
    question: str,
    target_level: str,
    retry_count: int = 0,
) -> str:
    """Convenience function for query transformation."""
    transformer = get_query_transformer()
    return transformer.transform(query, question, target_level, retry_count)
