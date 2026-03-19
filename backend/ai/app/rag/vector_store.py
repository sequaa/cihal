"""Vector store operations using pgvector with BGE-M3 embeddings."""

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import List

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_postgres import PGVector

from app.config import get_settings
from app.orchestrator import get_model_manager
from app.rag.semantic_chunker import get_semantic_chunker, SemanticChunk
from app.rag.reranker import conditional_rerank
from app.processing.processor import ContentType

logger = logging.getLogger(__name__)

COLLECTION_NAME = "youtube_content"


class BGEEmbeddings(Embeddings):
    """LangChain-compatible embeddings wrapper for BGE-M3."""

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple documents (Sync for LangChain compatibility)."""
        manager = get_model_manager()
        return manager.embed(texts)

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query (Sync for LangChain compatibility)."""
        manager = get_model_manager()
        return manager.embed_query(text)


@lru_cache
def get_embeddings() -> BGEEmbeddings:
    """Get cached BGE embeddings instance."""
    return BGEEmbeddings()


@lru_cache
def get_vector_store() -> PGVector:
    """Get cached PGVector instance with BGE-M3 embeddings."""
    settings = get_settings()
    return PGVector(
        embeddings=get_embeddings(),
        collection_name=COLLECTION_NAME,
        connection=settings.db_connection_string,
        use_jsonb=True,
    )


@dataclass
class ChunkMetadata:
    """Metadata for a content chunk."""

    video_id: str
    content_type: ContentType
    chunk_index: int
    start_index: int | None = None
    end_index: int | None = None
    start_time: float | None = None
    end_time: float | None = None
    title: str | None = None
    channel: str | None = None
    # Extended metadata for OPIc-specific filtering
    video_category: str | None = None  # STRATEGY, MOCK_EXAM, etc.
    level: str | None = None  # IM2, IM3, IH, AL
    topic_category: str | None = None  # SURVEY, UNEXPECTED
    question_type: str | None = None  # ROLEPLAY, PAST_EXPERIENCE, etc.
    skill: list[str] | None = None  # 발음, 억양, 템플릿 등
    instructor: str | None = None  # 강사명


def add_content(
    text: str,
    video_id: str,
    content_type: ContentType,
    title: str | None = None,
    channel: str | None = None,
    start_time: float | None = None,
    video_category: str | None = None,
    level: str | None = None,
    topic_category: str | None = None,
    question_type: str | None = None,
    skill: list[str] | None = None,
    instructor: str | None = None,
) -> int:
    """
    Add content to vector store with chunking.

    Args:
        text: Content text to add
        video_id: YouTube video ID
        content_type: 'raw' or 'processed'
        title: Video title
        channel: Channel name
        start_time: Start time for time-segmented content
        video_category: Category (e.g., STRATEGY, MOCK_EXAM)
        level: OPIc level (IM2, IM3, IH, AL)
        topic_category: Topic category (SURVEY, UNEXPECTED)
        question_type: Question type (ROLEPLAY, PAST_EXPERIENCE, etc)
        skill: Skills covered (발음, 억양, 템플릿 등)
        instructor: Instructor name

    Returns:
        Number of chunks added
    """
    vector_store = get_vector_store()
    chunker = get_semantic_chunker()

    chunks: list[SemanticChunk] = chunker.chunk_text(text)
    documents = []

    for i, chunk in enumerate(chunks):
        metadata = {
            "video_id": video_id,
            "content_type": content_type.value,
            "chunk_index": i,
            "start_index": chunk.start_index,
            "end_index": chunk.end_index,
            "title": title,
            "channel": channel,
        }

        if start_time is not None:
            metadata["start_time"] = start_time
        if video_category is not None:
            metadata["video_category"] = video_category
        if level is not None:
            metadata["level"] = level
        if topic_category is not None:
            metadata["topic_category"] = topic_category
        if question_type is not None:
            metadata["question_type"] = question_type
        if skill is not None:
            metadata["skill"] = skill
        if instructor is not None:
            metadata["instructor"] = instructor

        doc = Document(page_content=chunk.content, metadata=metadata)
        documents.append(doc)

    if documents:
        vector_store.add_documents(documents)
        logger.info(
            f"Added {len(documents)} chunks for video {video_id} ({content_type.value})"
        )

    return len(documents)


def add_documents(documents: list[Document]) -> None:
    """Add pre-built documents to vector store."""
    vector_store = get_vector_store()
    vector_store.add_documents(documents)


def search(
    query: str,
    k: int = 5,
    content_type: ContentType | None = None,
    video_id: str | None = None,
) -> list[tuple[Document, float]]:
    """
    Search for similar content.

    Args:
        query: Search query
        k: Number of results
        content_type: Filter by content type
        video_id: Filter by video ID

    Returns:
        List of (Document, score) tuples
    """
    vector_store = get_vector_store()

    # Build filter if needed
    filter_dict = {}
    if content_type:
        filter_dict["content_type"] = content_type.value
    if video_id:
        filter_dict["video_id"] = video_id

    if filter_dict:
        results = vector_store.similarity_search_with_score(
            query, k=k, filter=filter_dict
        )
    else:
        results = vector_store.similarity_search_with_score(query, k=k)

    return results


def search_simple(
    query: str,
    k: int = 5,
    content_type: ContentType | None = None,
) -> list[Document]:
    """Search and return documents only (no scores)."""
    results = search(query, k, content_type)
    return [doc for doc, _ in results]


def search_reranked(
    query: str,
    k: int = 5,
    fetch_k: int = 15,
    content_type: ContentType | None = None,
    video_id: str | None = None,
) -> list[Document]:
    """
    Search and conditionally rerank for better accuracy.
    First fetches more documents (fetch_k), then reranks to top k.
    """
    initial_results = search(query, fetch_k, content_type, video_id)
    
    if not initial_results:
        return []
        
    documents = [doc for doc, _ in initial_results]
    scores = [score for _, score in initial_results]
    
    return conditional_rerank(
        query=query,
        documents=documents,
        scores=scores,
        top_k=k
    )


def delete_video_content(video_id: str) -> None:
    """Delete all content for a video."""
    logger.warning(
        f"Delete by video_id not directly supported in langchain-postgres. "
        f"Consider using direct SQL: DELETE FROM langchain_pg_embedding "
        f"WHERE cmetadata->>'video_id' = '{video_id}'"
    )


def get_video_raw_text(video_id: str) -> str | None:
    """
    Retrieve original raw transcript text from vector store for re-analysis.
    Used for short-circuiting download/STT.
    """
    results = search(
        query="",  # Empty query with filter
        k=100,  # Grab all potential chunks
        content_type=ContentType.RAW,
        video_id=video_id,
    )

    if not results:
        return None

    # Sort by chunk_index to maintain order
    docs = [doc for doc, _ in results]
    docs.sort(key=lambda x: x.metadata.get("chunk_index", 0))

    return " ".join([doc.page_content for doc in docs])

