"""RAG chain for OPIc question answering using MLX-LM."""

import logging
from dataclasses import dataclass

from langchain_core.documents import Document

from app.config import get_settings
from app.orchestrator import get_model_manager
from app.rag.vector_store import get_vector_store
from app.processing.processor import ContentType

logger = logging.getLogger(__name__)

OPIC_RAG_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) tutor.
Answer the user's question based on the provided learning materials.

## Reference Materials:
{context}

## User Question:
{question}

## Guidelines:
1. Answer based on the provided materials when relevant
2. If the materials don't cover the topic, provide general OPIc advice
3. Include example phrases or sentences when helpful
4. Keep answers practical and actionable
5. Use a friendly, encouraging tone
6. Answer in the same language as the question

## Answer:"""


def _extract_final_answer(response: str) -> str:
    """
    Extract final answer from LLM response, removing thinking process.

    Qwen3 models use <think>...</think> tags for chain-of-thought reasoning.
    This function extracts only the final answer after the thinking process.
    """
    import re

    # Remove <think>...</think> blocks (including nested content)
    cleaned = re.sub(r"<think>.*?</think>", "", response, flags=re.DOTALL)

    # Handle case where thinking ends with </think>
    if "</think>" in response:
        parts = response.split("</think>")
        cleaned = parts[-1]

    # Handle Qwen3 thinking without tags (starts with reasoning, then gives answer)
    # Look for patterns like "Okay, here's", "Here's", "Based on", etc.
    answer_patterns = [
        r"(?:^|\n)(Okay,?\s*here'?s?\s)",
        r"(?:^|\n)(Here'?s?\s+(?:a|the|my)\s)",
        r"(?:^|\n)(Based on (?:the|these)\s+materials?[,:]?\s)",
        r"(?:^|\n)(###\s*\d*\.?\s*\*?\*?[A-Z])",  # Markdown headers like ### 1. **
    ]

    for pattern in answer_patterns:
        match = re.search(pattern, cleaned, re.IGNORECASE)
        if match:
            cleaned = cleaned[match.start():].strip()
            # Remove leading newline if present
            if cleaned.startswith('\n'):
                cleaned = cleaned[1:]
            break

    return cleaned.strip()


@dataclass
class RAGResponse:
    """Response from RAG query."""

    answer: str
    sources: list[dict]
    query: str


def format_docs(docs: list[Document]) -> str:
    """Format documents for context."""
    formatted = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        source_info = f"[Source {i}: {meta.get('title', 'Unknown')}]"
        formatted.append(f"{source_info}\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)


def query(
    question: str,
    k: int = 3,
    content_type: ContentType | None = None,
) -> RAGResponse:
    """
    Query the RAG system using MLX-LM.

    Args:
        question: User question
        k: Number of sources to retrieve
        content_type: Filter by content type

    Returns:
        RAGResponse with answer and sources
    """
    settings = get_settings()
    manager = get_model_manager()
    vector_store = get_vector_store()

    # Configure retriever with MMR for diversity
    search_kwargs = {
        "k": k,
        "fetch_k": k * 3,  # Fetch more candidates for MMR selection
        "lambda_mult": 0.7,  # Balance between relevance (1.0) and diversity (0.0)
    }
    if content_type:
        search_kwargs["filter"] = {"content_type": content_type.value}

    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs=search_kwargs,
    )

    # Retrieve documents
    docs = retriever.invoke(question)

    # Build context
    context = format_docs(docs)

    # Build prompt
    prompt = OPIC_RAG_PROMPT.format(context=context, question=question)

    # Generate answer using MLX-LM
    logger.info(f"Generating RAG response for: {question[:50]}...")
    raw_answer = manager.generate(
        prompt=prompt,
        max_tokens=settings.llm_max_tokens,
        temperature=settings.llm_temperature,
    )

    # Extract final answer (remove Qwen3 thinking process)
    answer = _extract_final_answer(raw_answer)

    # Build sources
    sources = [
        {
            "content": doc.page_content[:200] + "..."
            if len(doc.page_content) > 200
            else doc.page_content,
            "video_id": doc.metadata.get("video_id"),
            "title": doc.metadata.get("title"),
            "content_type": doc.metadata.get("content_type"),
        }
        for doc in docs
    ]

    return RAGResponse(answer=answer.strip(), sources=sources, query=question)


async def query_async(
    question: str,
    k: int = 3,
    content_type: ContentType | None = None,
) -> RAGResponse:
    """
    Async version of query with GPU lock.

    Uses GPU lock to prevent concurrent heavy operations.
    """
    import asyncio

    manager = get_model_manager()

    async with manager.gpu_lock:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, query, question, k, content_type)
