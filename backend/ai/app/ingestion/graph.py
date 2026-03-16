"""LangGraph-based self-correcting ingestion pipeline.

Replaces the legacy pipeline.py with a stateful graph that supports:
- Self-correcting LLM retries (error feedback injection)
- Pydantic strict schema validation
- Raw chunk immediate storage (PARTIAL fallback)
- Membership-restricted video detection (SKIPPED)
- Extended metadata propagation to vector DB
"""

import logging
from typing import TypedDict, List, Optional, Callable
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.youtube.extractor import extract_content, MembershipRestrictedError
from app.processing.processor import ProcessedContent, OPIC_PROCESSING_PROMPT, extract_json, ContentType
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
    question_type: Optional[str]
    video_tags: List[str]
    instructor: Optional[str]


# ============ Graph Nodes ============


def fetch_transcript_node(state: IngestionState) -> dict:
    """Fetch transcript and metadata. 
    
    Includes duration check (SKIP), intelligent shortcut (VDB), 
    and immediate RDB persistence.
    """
    url = state["video_url"]
    settings = get_settings()
    
    # 1. Extract video_id for early operations
    from app.youtube.downloader import YoutubeDownloader, get_video_metadata
    from app.db.video_db import update_video_metadata
    video_id = YoutubeDownloader.extract_video_id(url)
    
    if not video_id:
        return {"final_status": FAILED, "error_message": "Invalid YouTube URL"}

    # 2. Get Metadata (Early) to check duration and persist basics
    metadata = get_video_metadata(video_id)
    if not metadata:
        return {"final_status": FAILED, "error_message": "Could not fetch video metadata"}

    # 3. Check duration (Skip if too long)
    if metadata.duration > settings.max_video_duration:
        logger.warning(f"[Graph] Video {video_id} is too long ({metadata.duration}s). Skipping.")
        # Persist skip status
        import asyncio
        asyncio.create_task(update_video_metadata(
            video_id=video_id, 
            status=SKIPPED, 
            title=metadata.title,
            error_message=f"VIDEO_TOO_LONG: {metadata.duration}s > {settings.max_video_duration}s"
        ))
        return {
            "final_status": SKIPPED,
            "video_id": video_id,
            "video_title": metadata.title,
            "error_message": "Video exceeds maximum duration threshold",
        }

    # 4. Immediate Persistence of basic info
    import asyncio
    asyncio.create_task(update_video_metadata(
        video_id=video_id,
        status="RUNNING",
        title=metadata.title
    ))

    # 5. Intelligent Shortcut (Check Vector DB)
    existing_raw = get_video_raw_text(video_id)
    if existing_raw:
        logger.info(f"[Graph] Found existing raw text for {video_id} in Vector DB. Short-circuiting...")
        return {
            "video_id": video_id,
            "raw_transcript": existing_raw,
            "video_title": metadata.title,
            "video_channel": metadata.channel,
            "retry_count": 0,
            "validation_errors": [],
        }

    # 6. Proceed with full extraction (STT/Transcript)
    logger.info(f"[Graph] Fetching transcript for {url}")
    try:
        extracted = extract_content(url)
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
    }


def store_raw_chunks_node(state: IngestionState) -> dict:
    """Store raw transcript chunks to vector DB immediately.
    
    This guarantees at least raw data is persisted even if LLM analysis fails later.
    """
    if state.get("final_status") in (FAILED, SKIPPED):
        return {}

    video_id = state["video_id"]
    raw_text = state["raw_transcript"]
    title = state.get("video_title")
    channel = state.get("video_channel")

    logger.info(f"[Graph] Storing raw chunks for {video_id}")

    raw_chunks = add_content(
        text=raw_text,
        video_id=video_id,
        content_type=ContentType.RAW,
        title=title,
        channel=channel,
    )

    logger.info(f"[Graph] Added {raw_chunks} raw chunks for {video_id}")
    return {"raw_chunks_count": raw_chunks}


def analyze_metadata_node(state: IngestionState) -> dict:
    """Analyze the text with LLM and extract raw JSON dict."""
    if state.get("final_status") in (FAILED, SKIPPED):
        return {}

    retry_count = state.get("retry_count", 0)
    video_id = state["video_id"]
    logger.info(f"[Graph] Analyzing metadata for {video_id} (Attempt {retry_count + 1})")

    manager = get_model_manager()
    settings = get_settings()

    context = ""
    if state.get("video_title"):
        context = f"Video Title: {state['video_title']}\n\n"

    prompt = OPIC_PROCESSING_PROMPT.format(text=context + state["raw_transcript"])

    # Inject self-correction feedback from previous validation errors
    errors = state.get("validation_errors", [])
    if errors:
        error_msg = "\n".join(errors)
        prompt += (
            f"\n\n## Feedback from Previous Attempt (MUST FIX):\n"
            f"Your previous JSON response had these validation errors:\n{error_msg}\n"
            f"Please ensure the new response fixes these issues completely.\n"
        )

    response = manager.generate(
        prompt=prompt,
        max_tokens=settings.llm_max_tokens,
        temperature=0.2,
    )

    try:
        raw_json = extract_json(response)
        return {"extracted_metadata": raw_json, "validation_errors": []}
    except Exception as e:
        logger.warning(f"[Graph] JSON parse failed for {video_id}: {e}. Raw response: {response[:500]}...")
        return {
            "extracted_metadata": None,
            "validation_errors": [f"JSON Parse Error: {str(e)}"],
        }


def validate_schema_node(state: IngestionState) -> dict:
    """Validate JSON using Pydantic strictly."""
    if state.get("final_status") in (FAILED, SKIPPED):
        return {}

    metadata = state.get("extracted_metadata")
    if not metadata:
        return {"retry_count": state.get("retry_count", 0) + 1}

    video_id = state["video_id"]
    logger.info(f"[Graph] Validating schema for {video_id}...")

    try:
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


def index_processed_node(state: IngestionState) -> dict:
    """Index validated metadata and processed text to Vector DB."""
    if state.get("validation_errors") and state.get("final_status") != COMPLETED:
        return {"final_status": PARTIAL}

    extracted_metadata = state.get("extracted_metadata", {})
    video_id = state["video_id"]
    title = state.get("video_title")

    category = extracted_metadata.get("video_category")
    level = extracted_metadata.get("target_level")
    topic_category = extracted_metadata.get("topic_category")
    question_type = extracted_metadata.get("question_type")
    tags_list = extracted_metadata.get("tags")
    instructor = extracted_metadata.get("instructor")

    logger.info(f"[Graph] Indexing processed content for {video_id} to pgvector...")

    processed_chunks = add_content(
        text=extracted_metadata.get("processed_text", ""),
        video_id=video_id,
        content_type=ContentType.PROCESSED,
        title=title,
        video_category=category,
        level=level,
        topic_category=topic_category,
        question_type=question_type,
        skill=tags_list,
        instructor=instructor,
    )

    logger.info(f"[Graph] Ingestion fully completed for {video_id}")
    return {
        "processed_chunks_count": processed_chunks,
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


def mark_partial_node(state: IngestionState) -> dict:
    """Terminal node: mark as PARTIAL when LLM analysis repeatedly fails."""
    video_id = state.get("video_id", "unknown")
    title = state.get("video_title")
    logger.warning(f"[Graph] {video_id} marked as PARTIAL — raw content only")
    
    # Ensure RDB is updated even on partial success
    from app.db.video_db import update_video_metadata
    import asyncio
    asyncio.create_task(update_video_metadata(
        video_id=video_id,
        status=PARTIAL,
        title=title,
        error_message="LLM metadata extraction failed after max retries"
    ))
    
    return {
        "final_status": PARTIAL,
        "error_message": "LLM metadata extraction failed after max retries",
    }


# ============ Graph Builder ============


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

    # fetch → store_raw → analyze → validate → (conditional)
    workflow.add_edge("fetch", "store_raw")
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
