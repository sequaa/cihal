"""Hybrid retriever combining Dense (BGE-M3) and Sparse (BM25) search with RRF fusion."""

import logging
from dataclasses import dataclass
from typing import Callable

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from app.rag.vector_store import get_vector_store, search
from app.processing.processor import ContentType

logger = logging.getLogger(__name__)


@dataclass
class HybridResult:
    """Result from hybrid search."""

    document: Document
    dense_rank: int | None
    sparse_rank: int | None
    rrf_score: float


class HybridRetriever:
    """
    Hybrid retriever using RRF (Reciprocal Rank Fusion).

    Combines dense vector search (BGE-M3) with sparse BM25 search
    for improved retrieval quality.
    """

    def __init__(
        self,
        dense_weight: float = 0.5,
        sparse_weight: float = 0.5,
        rrf_k: int = 60,
        tokenizer: Callable[[str], list[str]] | None = None,
    ):
        """
        Initialize hybrid retriever.

        Args:
            dense_weight: Weight for dense search results (0-1)
            sparse_weight: Weight for sparse search results (0-1)
            rrf_k: RRF constant (default 60, standard value)
            tokenizer: Custom tokenizer for BM25, defaults to simple split
        """
        self.dense_weight = dense_weight
        self.sparse_weight = sparse_weight
        self.rrf_k = rrf_k
        self.tokenizer = tokenizer or self._default_tokenizer

        # BM25 index (lazy loaded)
        self._bm25: BM25Okapi | None = None
        self._corpus_docs: list[Document] = []

    @staticmethod
    def _default_tokenizer(text: str) -> list[str]:
        """Simple whitespace tokenizer with lowercase."""
        return text.lower().split()

    def build_bm25_index(self, documents: list[Document]) -> None:
        """
        Build BM25 index from documents.

        Args:
            documents: List of documents to index
        """
        self._corpus_docs = documents
        tokenized_corpus = [
            self.tokenizer(doc.page_content) for doc in documents
        ]
        self._bm25 = BM25Okapi(tokenized_corpus)
        logger.info(f"Built BM25 index with {len(documents)} documents")

    def _sparse_search(
        self, query: str, k: int
    ) -> list[tuple[Document, int]]:
        """
        Search using BM25.

        Args:
            query: Search query
            k: Number of results

        Returns:
            List of (document, rank) tuples
        """
        if self._bm25 is None:
            logger.warning("BM25 index not built, skipping sparse search")
            return []

        tokenized_query = self.tokenizer(query)
        scores = self._bm25.get_scores(tokenized_query)

        # Get top-k indices
        top_indices = sorted(
            range(len(scores)), key=lambda i: scores[i], reverse=True
        )[:k]

        return [
            (self._corpus_docs[idx], rank)
            for rank, idx in enumerate(top_indices)
        ]

    def _dense_search(
        self,
        query: str,
        k: int,
        content_type: ContentType | None = None,
    ) -> list[tuple[Document, int]]:
        """
        Search using dense embeddings.

        Args:
            query: Search query
            k: Number of results
            content_type: Optional filter

        Returns:
            List of (document, rank) tuples
        """
        results = search(query, k=k, content_type=content_type)
        return [(doc, rank) for rank, (doc, _score) in enumerate(results)]

    def _rrf_fusion(
        self,
        dense_results: list[tuple[Document, int]],
        sparse_results: list[tuple[Document, int]],
    ) -> list[HybridResult]:
        """
        Combine results using Reciprocal Rank Fusion.

        RRF Score = sum(weight / (k + rank)) for each ranking

        Args:
            dense_results: Results from dense search
            sparse_results: Results from sparse search

        Returns:
            Fused results sorted by RRF score
        """
        # Track scores by document content (as unique key)
        scores: dict[str, dict] = {}

        # Process dense results
        for doc, rank in dense_results:
            key = doc.page_content
            if key not in scores:
                scores[key] = {
                    "document": doc,
                    "dense_rank": None,
                    "sparse_rank": None,
                    "rrf_score": 0.0,
                }
            scores[key]["dense_rank"] = rank
            scores[key]["rrf_score"] += self.dense_weight / (self.rrf_k + rank)

        # Process sparse results
        for doc, rank in sparse_results:
            key = doc.page_content
            if key not in scores:
                scores[key] = {
                    "document": doc,
                    "dense_rank": None,
                    "sparse_rank": None,
                    "rrf_score": 0.0,
                }
            scores[key]["sparse_rank"] = rank
            scores[key]["rrf_score"] += self.sparse_weight / (self.rrf_k + rank)

        # Convert to HybridResult and sort
        results = [
            HybridResult(
                document=data["document"],
                dense_rank=data["dense_rank"],
                sparse_rank=data["sparse_rank"],
                rrf_score=data["rrf_score"],
            )
            for data in scores.values()
        ]

        return sorted(results, key=lambda x: x.rrf_score, reverse=True)

    def search(
        self,
        query: str,
        k: int = 5,
        fetch_k: int | None = None,
        content_type: ContentType | None = None,
    ) -> list[HybridResult]:
        """
        Perform hybrid search combining dense and sparse retrieval.

        Args:
            query: Search query
            k: Number of final results
            fetch_k: Number of candidates to fetch from each retriever
                     (default: k * 3)
            content_type: Optional content type filter

        Returns:
            List of HybridResult sorted by RRF score
        """
        fetch_k = fetch_k or k * 3

        # Get results from both retrievers
        dense_results = self._dense_search(query, fetch_k, content_type)
        sparse_results = self._sparse_search(query, fetch_k)

        # Fuse and return top-k
        fused = self._rrf_fusion(dense_results, sparse_results)

        logger.debug(
            f"Hybrid search: {len(dense_results)} dense, "
            f"{len(sparse_results)} sparse, {len(fused)} fused"
        )

        return fused[:k]

    def search_documents(
        self,
        query: str,
        k: int = 5,
        content_type: ContentType | None = None,
    ) -> list[Document]:
        """
        Convenience method that returns only documents.

        Args:
            query: Search query
            k: Number of results
            content_type: Optional filter

        Returns:
            List of Documents
        """
        results = self.search(query, k, content_type=content_type)
        return [r.document for r in results]


# Module-level instance for convenience
_hybrid_retriever: HybridRetriever | None = None


def get_hybrid_retriever() -> HybridRetriever:
    """Get or create singleton HybridRetriever instance."""
    global _hybrid_retriever
    if _hybrid_retriever is None:
        _hybrid_retriever = HybridRetriever()
    return _hybrid_retriever


def hybrid_search(
    query: str,
    k: int = 5,
    content_type: ContentType | None = None,
) -> list[Document]:
    """
    Convenience function for hybrid search.

    Note: BM25 index must be built first via build_bm25_index()
    for sparse search to be effective.
    """
    retriever = get_hybrid_retriever()
    return retriever.search_documents(query, k, content_type)
