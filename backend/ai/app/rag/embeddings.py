"""Embedding utilities using BGE-M3 via sentence-transformers."""

import logging

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)


def get_text_splitter(
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> RecursiveCharacterTextSplitter:
    """Get text splitter with configurable chunk settings."""
    settings = get_settings()

    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.chunk_size,
        chunk_overlap=chunk_overlap or settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )


def embed_text(text: str) -> list[float]:
    """
    Embed a single text string using BGE-M3.

    Args:
        text: Text to embed

    Returns:
        1024-dimensional embedding vector
    """
    manager = get_model_manager()
    return manager.embed_query(text)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Embed multiple texts using BGE-M3.

    Args:
        texts: List of texts to embed

    Returns:
        List of 1024-dimensional embedding vectors
    """
    manager = get_model_manager()
    return manager.embed(texts)


def chunk_text(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[str]:
    """Split text into chunks."""
    splitter = get_text_splitter(chunk_size, chunk_overlap)
    return splitter.split_text(text)
