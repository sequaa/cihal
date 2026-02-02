"""Conditional reranker using BGE-Reranker v2-m3."""

import logging
from dataclasses import dataclass

from langchain_core.documents import Document

logger = logging.getLogger(__name__)

# Reranker model configuration
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"


@dataclass
class RerankResult:
    """Result from reranking."""

    document: Document
    original_rank: int
    rerank_score: float


class Reranker:
    """
    Reranker using BGE-Reranker v2-m3 for cross-encoder scoring.

    Provides conditional reranking to avoid unnecessary latency
    when initial results are already high-confidence.
    """

    def __init__(
        self,
        model_name: str = RERANKER_MODEL,
        score_threshold: float = 0.1,
        query_complexity_threshold: int = 10,
    ):
        """
        Initialize reranker.

        Args:
            model_name: HuggingFace model name for reranker
            score_threshold: Min score variance to skip reranking
            query_complexity_threshold: Word count threshold for complex queries
        """
        self.model_name = model_name
        self.score_threshold = score_threshold
        self.query_complexity_threshold = query_complexity_threshold

        self._model = None

    def _load_model(self):
        """Lazy load the reranker model."""
        if self._model is not None:
            return self._model

        logger.info(f"Loading reranker model: {self.model_name}")

        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(self.model_name)
        logger.info("Reranker model loaded")

        return self._model

    def unload_model(self):
        """Unload model to free memory."""
        if self._model is not None:
            del self._model
            self._model = None
            logger.info("Reranker model unloaded")

    def should_rerank(
        self,
        query: str,
        scores: list[float] | None = None,
    ) -> bool:
        """
        Determine if reranking is beneficial.

        Reranking adds latency (~200-500ms), so we skip it when:
        - Query is simple (few words)
        - Initial results have high score variance (clear winner)

        Args:
            query: The search query
            scores: Optional list of initial retrieval scores

        Returns:
            True if reranking is recommended
        """
        # Complex queries benefit from reranking
        word_count = len(query.split())
        if word_count > self.query_complexity_threshold:
            logger.debug(f"Reranking: complex query ({word_count} words)")
            return True

        # Low score variance means ambiguous results - rerank helps
        if scores and len(scores) >= 2:
            score_variance = max(scores) - min(scores)
            if score_variance < self.score_threshold:
                logger.debug(
                    f"Reranking: low score variance ({score_variance:.3f})"
                )
                return True

        logger.debug("Skipping reranking: simple query, clear results")
        return False

    def rerank(
        self,
        query: str,
        documents: list[Document],
        top_k: int | None = None,
    ) -> list[RerankResult]:
        """
        Rerank documents using cross-encoder scoring.

        Args:
            query: The search query
            documents: Documents to rerank
            top_k: Number of top results to return (default: all)

        Returns:
            List of RerankResult sorted by rerank score
        """
        if not documents:
            return []

        model = self._load_model()

        # Prepare query-document pairs
        pairs = [(query, doc.page_content) for doc in documents]

        # Get cross-encoder scores
        scores = model.predict(pairs)

        # Create results with original rank
        results = [
            RerankResult(
                document=doc,
                original_rank=i,
                rerank_score=float(score),
            )
            for i, (doc, score) in enumerate(zip(documents, scores))
        ]

        # Sort by rerank score (descending)
        results.sort(key=lambda x: x.rerank_score, reverse=True)

        if top_k:
            results = results[:top_k]

        logger.debug(
            f"Reranked {len(documents)} documents, "
            f"top score: {results[0].rerank_score:.3f}"
        )

        return results

    def rerank_documents(
        self,
        query: str,
        documents: list[Document],
        top_k: int | None = None,
    ) -> list[Document]:
        """
        Convenience method that returns only documents.

        Args:
            query: The search query
            documents: Documents to rerank
            top_k: Number of results

        Returns:
            List of reranked Documents
        """
        results = self.rerank(query, documents, top_k)
        return [r.document for r in results]

    def conditional_rerank(
        self,
        query: str,
        documents: list[Document],
        scores: list[float] | None = None,
        top_k: int | None = None,
    ) -> list[Document]:
        """
        Conditionally rerank documents based on query complexity and score variance.

        Args:
            query: The search query
            documents: Documents to potentially rerank
            scores: Initial retrieval scores (for determining if rerank needed)
            top_k: Number of results

        Returns:
            List of Documents (reranked if beneficial, otherwise original order)
        """
        if not documents:
            return []

        if self.should_rerank(query, scores):
            return self.rerank_documents(query, documents, top_k)

        # Return original order, truncated if needed
        if top_k:
            return documents[:top_k]
        return documents


# Module-level instance
_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    """Get or create singleton Reranker instance."""
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker


def conditional_rerank(
    query: str,
    documents: list[Document],
    scores: list[float] | None = None,
    top_k: int | None = None,
) -> list[Document]:
    """
    Convenience function for conditional reranking.

    Args:
        query: Search query
        documents: Documents to potentially rerank
        scores: Initial retrieval scores
        top_k: Number of results

    Returns:
        List of documents (reranked if beneficial)
    """
    reranker = get_reranker()
    return reranker.conditional_rerank(query, documents, scores, top_k)
