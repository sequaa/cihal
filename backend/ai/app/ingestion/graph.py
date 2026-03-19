"""LangGraph-based self-correcting ingestion pipeline.

Replaces the legacy pipeline.py with a stateful graph that supports:
- Self-correcting LLM retries (error feedback injection)
- Pydantic strict schema validation
- Raw chunk immediate storage (PARTIAL fallback)
- Membership-restricted video detection (SKIPPED)
- Extended metadata propagation to vector DB
"""

import logging
import asyncio
from typing import TypedDict, List, Optional, Callable
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.youtube.extractor import extract_content, MembershipRestrictedError
from app.processing.processor import ProcessedContent, ContentType
from app.orchestrator import get_model_manager
from app.config import get_settings
from app.rag.vector_store import add_content, get_video_raw_text

logger = logging.getLogger(__name__)


# ============ Final statuses (matches DB status column) ============

COMPLETED = "COMPLETED"
PARTIAL = "PARTIAL"
FAILED = "FAILED"
SKIPPED = "SKIPPED"


class IngestionState(TypedDict):
    """State context spanning across ingestion graph nodes."""
    video_url: str
    video_id: Optional[str]
    video_title: Optional[str]
    video_channel: Optional[str]
    raw_transcript: Optional[str]
    extracted_metadata: Optional[dict]
    validation_errors: List[str]
    retry_count: int
    raw_chunks_count: int
    processed_chunks_count: int
    final_status: str       # COMPLETED, PARTIAL, FAILED, SKIPPED
    error_message: Optional[str]
    # Extracted metadata fields for RDB update
    video_category: Optional[str]
    target_level: Optional[str]
    topic_category: Optional[str]
    question_type: Optional[str]
    video_tags: List[str]
    instructor: Optional[str]
    is_shortcut: bool       # True if raw text found in Vector DB, skip store_raw


# ============ Graph Nodes ============


async def fetch_transcript_node(state: IngestionState) -> dict:
    """Fetch transcript and metadata. 
    
    Includes duration check (SKIP), intelligent shortcut (VDB), 
    and immediate RDB persistence.
    """
    url = state["video_url"]
    settings = get_settings()
    
    # 1. Extract video_id for early operations
    from app.youtube.downloader import get_video_metadata
    from app.youtube.transcript import extract_video_id
    from app.db.video_db import update_video_metadata
    video_id = extract_video_id(url)
    
    if not video_id:
        return {"final_status": FAILED, "error_message": "Invalid YouTube URL"}

    # 2. Get Metadata (Early) to check duration and persist basics
    try:
        metadata = await asyncio.to_thread(get_video_metadata, video_id)
    except Exception as e:
        error_msg = str(e).lower()
        if "members" in error_msg or "vip" in error_msg or "membership" in error_msg:
            logger.warning(f"[Graph] Membership-restricted video detected during metadata fetch: {url}")
            return {
                "final_status": SKIPPED,
                "error_message": f"Membership-restricted (Metadata): {str(e)}",
            }
        raise

    if not metadata:
        return {"final_status": FAILED, "error_message": "Could not fetch video metadata"}

    # 3. Check duration (Skip if too long)
    if metadata.duration > settings.max_video_duration:
        logger.warning(f"[Graph] Video {video_id} is too long ({metadata.duration}s). Skipping.")
        # Persist skip status
        await update_video_metadata(
            video_id=video_id, 
            status=SKIPPED, 
            title=metadata.title,
            error_message=f"VIDEO_TOO_LONG: {metadata.duration}s > {settings.max_video_duration}s"
        )
        return {
            "final_status": SKIPPED,
            "video_id": video_id,
            "video_title": metadata.title,
            "error_message": "Video exceeds maximum duration threshold",
        }

    # 4. Immediate Persistence of basic info
    await update_video_metadata(
        video_id=video_id,
        status="RUNNING",
        title=metadata.title
    )

    # 5. Intelligent Shortcut (Check Vector DB)
    existing_raw = await asyncio.to_thread(get_video_raw_text, video_id)
    if existing_raw:
        logger.info(f"[Graph] Found existing raw text for {video_id} in Vector DB. Short-circuiting...")
        return {
            "video_id": video_id,
            "raw_transcript": existing_raw,
            "video_title": metadata.title,
            "video_channel": metadata.channel,
            "retry_count": 0,
            "validation_errors": [],
            "is_shortcut": True,
        }

    # 6. Proceed with full extraction (STT/Transcript)
    logger.info(f"[Graph] Fetching transcript for {url}")
    try:
        extracted = await asyncio.to_thread(extract_content, url)
    except MembershipRestrictedError as e:
        logger.warning(f"[Graph] Membership-restricted video detected: {url}")
        return {
            "final_status": SKIPPED,
            "error_message": f"Membership-restricted: {str(e)}",
        }
    except Exception as e:
        return {
            "final_status": FAILED,
            "error_message": f"Extraction exception: {str(e)}",
        }

    if not extracted:
        return {
            "final_status": FAILED,
            "error_message": "Failed to extract content from video",
        }

    return {
        "video_id": extracted.video_id,
        "raw_transcript": extracted.text,
        "video_title": extracted.metadata.title if extracted.metadata else metadata.title,
        "video_channel": extracted.metadata.channel if extracted.metadata else metadata.channel,
        "retry_count": 0,
        "validation_errors": [],
        "is_shortcut": False,
    }


async def store_raw_chunks_node(state: IngestionState) -> dict:
    """Store raw transcript chunks to vector DB immediately.
    
    This guarantees at least raw data is persisted even if LLM analysis fails later.
    """
    if state.get("final_status") in (FAILED, SKIPPED) or state.get("is_shortcut"):
        if state.get("is_shortcut"):
            logger.info(f"[Graph] Skipping store_raw_chunks for {state.get('video_id')} (Shortcut active)")
        return {}

    video_id = state["video_id"]
    raw_text = state["raw_transcript"]
    title = state.get("video_title")
    channel = state.get("video_channel")

    logger.info(f"[Graph] Storing raw chunks for {video_id}")

    raw_chunks = await asyncio.to_thread(
        add_content,
        text=raw_text,
        video_id=video_id,
        content_type=ContentType.RAW,
        title=title,
        channel=channel,
    )

    logger.info(f"[Graph] Added {raw_chunks} raw chunks for {video_id}")
    return {"raw_chunks_count": raw_chunks}


async def analyze_metadata_node(state: IngestionState) -> dict:
    """Analyze the text with LLM and extract raw JSON dict."""
    if state.get("final_status") in (FAILED, SKIPPED):
        return {}

    retry_count = state.get("retry_count", 0)
    video_id = state["video_id"]
    logger.info(f"[Graph] Analyzing metadata for {video_id} (Attempt {retry_count + 1})")

    from app.processing.processor import process_content_async

    # Use the optimized process_content_async which handles:
    # 1. Text truncation (10k chars)
    # 2. Chat Templates (system/user separation)
    # 3. JSON extraction & error handling
    # 4. Temperature 0.0 & max_tokens 2048
    processed = await process_content_async(
        text=state["raw_transcript"],
        video_title=state.get("video_title")
    )

    if processed:
        # Pydantic model dump for state
        return {
            "extracted_metadata": processed.model_dump(),
            "validation_errors": []
        }
    else:
        logger.warning(f"[Graph] Metadata analysis failed for {video_id}")
        return {
            "extracted_metadata": None,
            "validation_errors": ["Analysis failed or returned invalid JSON"],
        }


async def validate_schema_node(state: IngestionState) -> dict:
    """Validate JSON using Pydantic strictly."""
    if state.get("final_status") in (FAILED, SKIPPED):
        return {}

    metadata = state.get("extracted_metadata")
    if not metadata:
        return {"retry_count": state.get("retry_count", 0) + 1}

    video_id = state["video_id"]
    logger.info(f"[Graph] Validating schema for {video_id}...")

    try:
        # Avoid "got multiple values for keyword argument 'original_text'" 
        # because the new process_content might already return it in the dict.
        metadata.pop("original_text", None)
        validated = ProcessedContent(**metadata, original_text=state["raw_transcript"])
        logger.info(
            f"[Graph] Schema validation passed: "
            f"Category={validated.video_category.value}, "
            f"Level={validated.target_level}, "
            f"TopicCategory={validated.topic_category}, "
            f"QuestionType={validated.question_type}"
        )
        return {
            "validation_errors": [],
            "extracted_metadata": validated.model_dump(),
        }
    except ValidationError as e:
        error_msgs = []
        for err in e.errors():
            loc = ".".join(map(str, err["loc"]))
            error_msgs.append(f"Field '{loc}': {err['msg']}")

        logger.warning(f"[Graph] Schema validation failed for {video_id}: {error_msgs}")
        return {
            "validation_errors": error_msgs,
            "retry_count": state.get("retry_count", 0) + 1,
        }
    except Exception as e:
        logger.warning(f"[Graph] Unexpected validation error for {video_id}: {str(e)}")
        return {
            "validation_errors": [str(e)],
            "retry_count": state.get("retry_count", 0) + 1,
        }


async def index_processed_node(state: IngestionState) -> dict:
    """Index validated metadata (No longer indexing processed text to Vector DB)."""
    if state.get("validation_errors") and state.get("final_status") != COMPLETED:
        return {"final_status": PARTIAL}

    extracted_metadata = state.get("extracted_metadata", {})
    video_id = state["video_id"]
    
    category = extracted_metadata.get("video_category")
    level = extracted_metadata.get("target_level")
    topic_category = extracted_metadata.get("topic_category")
    question_type = extracted_metadata.get("question_type")
    tags_list = extracted_metadata.get("tags")
    instructor = extracted_metadata.get("instructor")

    logger.info(f"[Graph] Metadata extraction completed for {video_id}. (Skipping processed text VDB indexing)")

    # We skip add_content for PROCESSED content-type as per optimization plan.
    # The raw content is already stored in store_raw_chunks_node.

    logger.info(f"[Graph] Ingestion fully completed for {video_id}")
    return {
        "processed_chunks_count": 0,
        "final_status": COMPLETED,
        "video_category": category,
        "target_level": level,
        "topic_category": topic_category,
        "question_type": question_type,
        "video_tags": tags_list if isinstance(tags_list, list) else [],
        "instructor": instructor,
    }


# ============ Conditional Edge ============


def check_validity(state: IngestionState):
    """Conditional edge: decide whether to retry, index, or terminate."""
    # Already terminated (FAILED/SKIPPED set in fetch)
    if state.get("final_status") in (FAILED, SKIPPED):
        return END

    # Validation passed → index processed content
    if not state.get("validation_errors"):
        return "index_processed"

    # Max retries exceeded → mark as PARTIAL (raw chunks already saved)
    if state.get("retry_count", 0) >= 3:
        logger.warning(
            f"[Graph] Max retries exceeded for {state.get('video_id')}. "
            f"Marking as PARTIAL (raw chunks saved)."
        )
        return "mark_partial"

    # Retry with error feedback
    return "analyze"


async def mark_partial_node(state: IngestionState) -> dict:
    """Terminal node: mark as PARTIAL when LLM analysis repeatedly fails."""
    video_id = state.get("video_id", "unknown")
    title = state.get("video_title")
    logger.warning(f"[Graph] {video_id} marked as PARTIAL — raw content only")
    
    # Ensure RDB is updated even on partial success
    from app.db.video_db import update_video_metadata
    await update_video_metadata(
        video_id=video_id,
        status=PARTIAL,
        title=title,
        error_message="LLM metadata extraction failed after max retries"
    )
    
    return {
        "final_status": PARTIAL,
        "error_message": "LLM metadata extraction failed after max retries",
    }


# ============ Graph Builder ============


def route_after_fetch(state: IngestionState):
    """Conditional edge: skip storage if shortcut is active."""
    if state.get("final_status") in (FAILED, SKIPPED):
        return END
    if state.get("is_shortcut"):
        return "analyze"
    return "store_raw"


def build_ingestion_graph():
    """Build and compile the ingestion StateGraph."""
    workflow = StateGraph(IngestionState)

    workflow.add_node("fetch", fetch_transcript_node)
    workflow.add_node("store_raw", store_raw_chunks_node)
    workflow.add_node("analyze", analyze_metadata_node)
    workflow.add_node("validate", validate_schema_node)
    workflow.add_node("index_processed", index_processed_node)
    workflow.add_node("mark_partial", mark_partial_node)

    workflow.set_entry_point("fetch")

    # Conditional flow after fetch: fetch → (store_raw OR analyze)
    workflow.add_conditional_edges(
        "fetch",
        route_after_fetch,
        {
            "store_raw": "store_raw",
            "analyze": "analyze",
            END: END
        }
    )
    
    # Rest of the flow
    workflow.add_edge("store_raw", "analyze")
    workflow.add_edge("analyze", "validate")

    workflow.add_conditional_edges(
        "validate",
        check_validity,
        {
            "analyze": "analyze",
            "index_processed": "index_processed",
            "mark_partial": "mark_partial",
            END: END,
        },
    )

    workflow.add_edge("index_processed", END)
    workflow.add_edge("mark_partial", END)

    return workflow.compile()


# Singleton compiled graph instance
_compiled_graph = None


def get_ingestion_graph():
    """Get or create the singleton compiled ingestion graph."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_ingestion_graph()
        logger.info("[Graph] Ingestion graph compiled")
    return _compiled_graph
