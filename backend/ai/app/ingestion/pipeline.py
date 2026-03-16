"""YouTube RAG ingestion pipeline."""

import logging
from dataclasses import dataclass
from enum import Enum

from app.youtube.extractor import extract_content, ExtractedContent, ExtractionMethod
from app.processing.processor import process_content, ContentType, ProcessedContent
from app.rag.vector_store import add_content

logger = logging.getLogger(__name__)


class IngestionStatus(str, Enum):
    """Status of ingestion job."""

    PENDING = "pending"
    EXTRACTING = "extracting"
    PROCESSING = "processing"
    EMBEDDING = "embedding"
    COMPLETED = "completed"
    PARTIAL = "partial"  # raw only: STT succeeded but LLM metadata extraction failed
    SKIPPED = "skipped"  # permanently inaccessible (e.g., membership-only videos)
    FAILED = "failed"


@dataclass
class IngestionResult:
    """Result of video ingestion."""

    video_id: str
    status: IngestionStatus
    extraction_method: ExtractionMethod | None = None
    raw_chunks: int = 0
    processed_chunks: int = 0
    error: str | None = None
    title: str | None = None
    channel: str | None = None
    target_level: str | None = None
    topic_category: str | None = None
    question_type: str | None = None


from typing import Callable

ProgressCallback = Callable[[int, str], None]


def ingest_video(
    url_or_id: str,
    process_content_flag: bool = True,
    languages: list[str] | None = None,
    progress_callback: ProgressCallback | None = None,
) -> IngestionResult:
    """
    Ingest a YouTube video into the RAG system.

    Pipeline:
    1. Extract content (transcript or STT)
    2. Optionally process content with Gemini
    3. Chunk and embed content
    4. Store in vector database

    Args:
        url_or_id: YouTube URL or video ID
        process_content_flag: Whether to create processed version
        languages: Preferred languages for transcript

    Returns:
        IngestionResult with status and statistics
    """
    from app.youtube.transcript import extract_video_id

    try:
        video_id = extract_video_id(url_or_id)
    except ValueError as e:
        return IngestionResult(
            video_id=url_or_id,
            status=IngestionStatus.FAILED,
            error=str(e),
        )

    result = IngestionResult(video_id=video_id, status=IngestionStatus.EXTRACTING)

    def report_progress(progress: int, step: str) -> None:
        if progress_callback:
            progress_callback(progress, step)

    # Step 1: Extract content
    report_progress(10, "extracting")
    logger.info(f"[{video_id}] Starting extraction...")

    extracted = extract_content(url_or_id, languages=languages)

    if not extracted:
        result.status = IngestionStatus.FAILED
        result.error = "Failed to extract content from video"
        logger.error(f"[{video_id}] Extraction failed")
        return result

    result.extraction_method = extracted.method
    result.title = extracted.metadata.title if extracted.metadata else None
    result.channel = extracted.metadata.channel if extracted.metadata else None

    logger.info(
        f"[{video_id}] Extracted via {extracted.method.value}: "
        f"{len(extracted.text)} chars"
    )

    # Step 2: Store raw content
    report_progress(40, "embedding_raw")
    result.status = IngestionStatus.EMBEDDING

    raw_chunks = add_content(
        text=extracted.text,
        video_id=video_id,
        content_type=ContentType.RAW,
        title=result.title,
        channel=result.channel,
    )
    result.raw_chunks = raw_chunks

    logger.info(f"[{video_id}] Added {raw_chunks} raw chunks")

    # Step 3: Process and store processed content
    if process_content_flag:
        report_progress(60, "processing")
        result.status = IngestionStatus.PROCESSING

        logger.info(f"[{video_id}] Processing content...")
        processed = process_content(extracted.text, video_title=result.title)

        if processed:
            report_progress(80, "embedding_processed")
            result.status = IngestionStatus.EMBEDDING

            processed_chunks = add_content(
                text=processed.processed_text,
                video_id=video_id,
                content_type=ContentType.PROCESSED,
                title=result.title,
                channel=result.channel,
            )
            result.processed_chunks = processed_chunks

            logger.info(f"[{video_id}] Added {processed_chunks} processed chunks")
            
            # Additional update: Extract specific metadata to fields
            result.target_level = processed.target_level
            result.topic_category = processed.topic_category
            result.question_type = processed.question_type
            
            # Fully completed (raw + processed)
            report_progress(100, "completed")
            result.status = IngestionStatus.COMPLETED
        else:
            # LLM processing failed - mark as PARTIAL so it can be retried later
            logger.warning(f"[{video_id}] Processing failed, raw content only → marking as PARTIAL")
            report_progress(100, "partial")
            result.status = IngestionStatus.PARTIAL
    else:
        # process_content_flag=False: raw only is intentional → mark as COMPLETED
        report_progress(100, "completed")
        result.status = IngestionStatus.COMPLETED

    return result


async def ingest_video_async(
    url_or_id: str,
    process_content_flag: bool = True,
    languages: list[str] | None = None,
) -> IngestionResult:
    """Async version of ingest_video."""
    import asyncio

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None, ingest_video, url_or_id, process_content_flag, languages
    )


def ingest_batch(
    urls_or_ids: list[str],
    process_content_flag: bool = True,
    languages: list[str] | None = None,
) -> list[IngestionResult]:
    """
    Ingest multiple videos.

    Args:
        urls_or_ids: List of YouTube URLs or video IDs
        process_content_flag: Whether to create processed versions
        languages: Preferred languages for transcript

    Returns:
        List of IngestionResult for each video
    """
    results = []

    for i, url_or_id in enumerate(urls_or_ids, 1):
        logger.info(f"Processing video {i}/{len(urls_or_ids)}: {url_or_id}")
        result = ingest_video(url_or_id, process_content_flag, languages)
        results.append(result)

    completed = sum(1 for r in results if r.status == IngestionStatus.COMPLETED)
    failed = sum(1 for r in results if r.status == IngestionStatus.FAILED)

    logger.info(f"Batch complete: {completed} succeeded, {failed} failed")

    return results
