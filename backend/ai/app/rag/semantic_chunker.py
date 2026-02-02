"""Semantic chunker that splits text based on embedding similarity."""

import logging
from dataclasses import dataclass

import numpy as np

from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)


@dataclass
class SemanticChunk:
    """A semantically coherent chunk of text."""

    content: str
    start_index: int  # Character position in original text
    end_index: int
    # Optional timing info for transcript segments
    start_time: float | None = None
    end_time: float | None = None


@dataclass
class TranscriptSegment:
    """A segment from transcript with timing information."""

    text: str
    start_time: float
    end_time: float


class SemanticChunker:
    """
    Splits text into semantically coherent chunks using embedding similarity.

    Instead of fixed-size chunks, this chunker:
    1. Splits text into sentences/segments
    2. Computes embeddings for each segment
    3. Identifies breakpoints where adjacent segments are dissimilar
    4. Groups similar consecutive segments into chunks
    """

    def __init__(
        self,
        similarity_threshold: float = 0.75,
        min_chunk_tokens: int = 100,
        max_chunk_tokens: int = 500,
        overlap_ratio: float = 0.15,
    ):
        """
        Initialize semantic chunker.

        Args:
            similarity_threshold: Cosine similarity threshold for splitting
            min_chunk_tokens: Minimum tokens per chunk
            max_chunk_tokens: Maximum tokens per chunk
            overlap_ratio: Overlap ratio between chunks (0-1)
        """
        self.similarity_threshold = similarity_threshold
        self.min_chunk_tokens = min_chunk_tokens
        self.max_chunk_tokens = max_chunk_tokens
        self.overlap_ratio = overlap_ratio

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Rough token count estimate (words * 1.3)."""
        return int(len(text.split()) * 1.3)

    @staticmethod
    def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

    def _split_into_sentences(self, text: str) -> list[str]:
        """
        Split text into sentences.

        Uses simple heuristics; could be replaced with NLTK/spaCy for better results.
        """
        import re

        # Split on sentence-ending punctuation followed by space or newline
        sentences = re.split(r'(?<=[.!?])\s+', text)

        # Filter out empty sentences and strip whitespace
        return [s.strip() for s in sentences if s.strip()]

    def _compute_breakpoints(
        self, embeddings: list[list[float]]
    ) -> list[int]:
        """
        Find indices where semantic shift occurs.

        Args:
            embeddings: List of embeddings for each segment

        Returns:
            List of breakpoint indices (where to split)
        """
        if len(embeddings) < 2:
            return []

        embeddings_np = np.array(embeddings)
        breakpoints = []

        for i in range(len(embeddings_np) - 1):
            similarity = self._cosine_similarity(
                embeddings_np[i], embeddings_np[i + 1]
            )
            if similarity < self.similarity_threshold:
                breakpoints.append(i + 1)

        return breakpoints

    def _merge_small_chunks(
        self, sentences: list[str], breakpoints: list[int]
    ) -> list[tuple[int, int]]:
        """
        Merge chunks that are too small.

        Args:
            sentences: List of sentences
            breakpoints: Split points

        Returns:
            List of (start_idx, end_idx) tuples for each chunk
        """
        # Add boundaries
        points = [0] + breakpoints + [len(sentences)]
        chunks = []

        i = 0
        while i < len(points) - 1:
            start = points[i]
            end = points[i + 1]

            # Calculate chunk size
            chunk_text = " ".join(sentences[start:end])
            tokens = self._estimate_tokens(chunk_text)

            # Merge with next if too small
            while tokens < self.min_chunk_tokens and i + 2 < len(points):
                i += 1
                end = points[i + 1]
                chunk_text = " ".join(sentences[start:end])
                tokens = self._estimate_tokens(chunk_text)

            chunks.append((start, end))
            i += 1

        return chunks

    def _add_overlap(
        self, sentences: list[str], chunk_ranges: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        """
        Add overlap between chunks.

        Args:
            sentences: List of sentences
            chunk_ranges: List of (start, end) tuples

        Returns:
            Adjusted chunk ranges with overlap
        """
        if len(chunk_ranges) < 2:
            return chunk_ranges

        result = []

        for i, (start, end) in enumerate(chunk_ranges):
            new_start = start
            new_end = end

            # Add overlap from previous chunk
            if i > 0:
                prev_start, prev_end = chunk_ranges[i - 1]
                overlap_size = int((prev_end - prev_start) * self.overlap_ratio)
                overlap_size = max(1, overlap_size)
                new_start = max(0, start - overlap_size)

            result.append((new_start, new_end))

        return result

    def chunk_text(self, text: str) -> list[SemanticChunk]:
        """
        Split text into semantic chunks.

        Args:
            text: Text to chunk

        Returns:
            List of SemanticChunk objects
        """
        # Split into sentences
        sentences = self._split_into_sentences(text)

        if not sentences:
            return []

        if len(sentences) == 1:
            return [
                SemanticChunk(
                    content=sentences[0],
                    start_index=0,
                    end_index=len(text),
                )
            ]

        # Get embeddings for each sentence
        manager = get_model_manager()
        embeddings = manager.embed(sentences)

        # Find semantic breakpoints
        breakpoints = self._compute_breakpoints(embeddings)

        # Create initial chunks respecting min size
        chunk_ranges = self._merge_small_chunks(sentences, breakpoints)

        # Enforce max size by splitting large chunks
        chunk_ranges = self._split_large_chunks(sentences, chunk_ranges)

        # Add overlap
        chunk_ranges = self._add_overlap(sentences, chunk_ranges)

        # Build SemanticChunk objects
        chunks = []
        char_pos = 0

        for start_idx, end_idx in chunk_ranges:
            chunk_sentences = sentences[start_idx:end_idx]
            content = " ".join(chunk_sentences)

            # Track character positions (approximate)
            start_char = text.find(sentences[start_idx])
            if start_char == -1:
                start_char = char_pos

            chunks.append(
                SemanticChunk(
                    content=content,
                    start_index=start_char,
                    end_index=start_char + len(content),
                )
            )

        logger.debug(
            f"Semantic chunking: {len(sentences)} sentences -> {len(chunks)} chunks"
        )

        return chunks

    def _split_large_chunks(
        self, sentences: list[str], chunk_ranges: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        """Split chunks that exceed max_chunk_tokens."""
        result = []

        for start, end in chunk_ranges:
            chunk_text = " ".join(sentences[start:end])
            tokens = self._estimate_tokens(chunk_text)

            if tokens <= self.max_chunk_tokens:
                result.append((start, end))
                continue

            # Split large chunk roughly in half
            mid = start + (end - start) // 2
            result.append((start, mid))
            result.append((mid, end))

        return result

    def chunk_transcript(
        self, segments: list[TranscriptSegment]
    ) -> list[SemanticChunk]:
        """
        Chunk transcript segments while preserving timing information.

        Args:
            segments: List of TranscriptSegment with timing

        Returns:
            List of SemanticChunk with timing preserved
        """
        if not segments:
            return []

        # Get embeddings for each segment
        texts = [seg.text for seg in segments]
        manager = get_model_manager()
        embeddings = manager.embed(texts)

        # Find breakpoints
        breakpoints = self._compute_breakpoints(embeddings)

        # Create chunk ranges
        chunk_ranges = self._merge_small_chunks(texts, breakpoints)
        chunk_ranges = self._split_large_chunks(texts, chunk_ranges)
        chunk_ranges = self._add_overlap(texts, chunk_ranges)

        # Build chunks with timing
        chunks = []

        for start_idx, end_idx in chunk_ranges:
            chunk_segments = segments[start_idx:end_idx]
            content = " ".join(seg.text for seg in chunk_segments)

            chunks.append(
                SemanticChunk(
                    content=content,
                    start_index=start_idx,
                    end_index=end_idx,
                    start_time=chunk_segments[0].start_time,
                    end_time=chunk_segments[-1].end_time,
                )
            )

        logger.debug(
            f"Transcript chunking: {len(segments)} segments -> {len(chunks)} chunks"
        )

        return chunks


# Module-level instance
_chunker: SemanticChunker | None = None


def get_semantic_chunker() -> SemanticChunker:
    """Get or create singleton SemanticChunker instance."""
    global _chunker
    if _chunker is None:
        _chunker = SemanticChunker()
    return _chunker


def semantic_chunk(text: str) -> list[str]:
    """
    Convenience function to chunk text semantically.

    Args:
        text: Text to chunk

    Returns:
        List of chunk strings
    """
    chunker = get_semantic_chunker()
    chunks = chunker.chunk_text(text)
    return [c.content for c in chunks]
