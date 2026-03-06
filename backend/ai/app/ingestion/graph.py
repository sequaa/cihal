"""LangGraph-based self-correcting ingestion pipeline."""

import logging
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.youtube.extractor import extract_content
from app.processing.processor import ProcessedContent, OPIC_PROCESSING_PROMPT, extract_json, ContentType
from app.orchestrator import get_model_manager
from app.config import get_settings
from app.rag.vector_store import add_content

logger = logging.getLogger(__name__)

class IngestionState(TypedDict):
    """State context spanning across ingestion graph nodes."""
    video_url: str
    video_id: Optional[str]
    video_title: Optional[str]
    raw_transcript: Optional[str]
    extracted_metadata: Optional[dict]
    validation_errors: List[str]
    retry_count: int
    success: bool

def fetch_transcript_node(state: IngestionState) -> dict:
    """Fetch transcript using YoutubeExtractor."""
    url = state["video_url"]
    logger.info(f"Fetching transcript for {url}")
    
    extracted = extract_content(url)
    if not extracted:
        errors = state.get("validation_errors", []) + ["Failed to fetch transcript or video properties."]
        return {"validation_errors": errors, "success": False}
        
    title = extracted.metadata.title if extracted.metadata else None
    return {
        "video_id": extracted.video_id,
        "raw_transcript": extracted.text,
        "video_title": title,
        "success": True,
        "retry_count": state.get("retry_count", 0),
        "validation_errors": []
    }

def analyze_metadata_node(state: IngestionState) -> dict:
    """Analyze the text with LLM and extract raw JSON dict."""
    if not state.get("success", False):
        return {}
        
    retry_count = state.get("retry_count", 0)
    logger.info(f"Analyzing metadata for {state['video_id']} (Attempt {retry_count + 1})")
    
    manager = get_model_manager()
    settings = get_settings()
    
    context = ""
    if state.get("video_title"):
        context = f"Video Title: {state['video_title']}\n\n"
        
    prompt = OPIC_PROCESSING_PROMPT.format(text=context + state["raw_transcript"])
    
    # Inject self-correction feedback if any
    errors = state.get("validation_errors", [])
    if errors:
        error_msg = "\n".join(errors)
        prompt += f"\n\n## Feedback from Previous Attempt (MUST FIX):\nYour previous JSON response had these validation errors:\n{error_msg}\nPlease ensure the new response fixes these issues completely.\n"
        
    response = manager.generate(prompt=prompt, max_tokens=settings.llm_max_tokens, temperature=0.2)
    
    try:
        raw_json = extract_json(response)
        return {"extracted_metadata": raw_json}
    except Exception as e:
        return {"validation_errors": [f"JSON Parse Error: {str(e)}"]}

def validate_schema_node(state: IngestionState) -> dict:
    """Validate JSON using Pydantic strictly."""
    if "extracted_metadata" not in state or not state["extracted_metadata"]:
        return {"retry_count": state.get("retry_count", 0) + 1}
        
    raw_json = state["extracted_metadata"]
    logger.info(f"Validating schema for {state['video_id']}...")
    
    try:
        validated = ProcessedContent(**raw_json, original_text=state["raw_transcript"])
        # Validation successful
        logger.info(f"Schema validation passed: Category={validated.video_category.value}, TopicCategory={validated.topic_category}, QuestionType={validated.question_type}")
        return {
            "validation_errors": [],
            "extracted_metadata": validated.model_dump()
        }
    except ValidationError as e:
        error_msgs = []
        for err in e.errors():
            loc = ".".join(map(str, err["loc"]))
            error_msgs.append(f"Field '{loc}': {err['msg']}")
            
        logger.warning(f"Schema validation failed: {error_msgs}")
        return {
            "validation_errors": error_msgs,
            "retry_count": state.get("retry_count", 0) + 1
        }
    except Exception as e:
        logger.warning(f"Unexpected validation error: {str(e)}")
        return {
            "validation_errors": [str(e)],
            "retry_count": state.get("retry_count", 0) + 1
        }

def index_to_vectorstore_node(state: IngestionState) -> dict:
    """Index validated metadata and documents to Vector DB."""
    if state.get("validation_errors"):
        return {"success": False}
        
    metadata = state["extracted_metadata"]
    video_id = state["video_id"]
    title = state.get("video_title")
    
    level = metadata.get("target_level")
    topic_category = metadata.get("topic_category")
    question_type = metadata.get("question_type")
    
    # Map pydantic tags to skill list internally required by vector_store
    tags_data = metadata.get("tags")
    skill_list = tags_data if isinstance(tags_data, list) else None

    logger.info(f"Indexing video {video_id} to vector store pgvector...")
    
    # Add raw chunk
    add_content(
        text=state["raw_transcript"],
        video_id=video_id,
        content_type=ContentType.RAW,
        title=title,
        level=level,
        topic_category=topic_category,
        question_type=question_type,
        skill=skill_list
    )
    
    # Add processed text chunk
    add_content(
        text=metadata["processed_text"],
        video_id=video_id,
        content_type=ContentType.PROCESSED,
        title=title,
        level=level,
        topic_category=topic_category,
        question_type=question_type,
        skill=skill_list
    )
    
    logger.info(f"Ingestion successful for {video_id}.")
    return {"success": True}

def check_validity(state: IngestionState):
    """Conditional Edge logic for looping."""
    if not state.get("success", True):
        return END
        
    if not state.get("validation_errors"):
        return "index"
        
    if state.get("retry_count", 0) >= 3:
        logger.error(f"Ingestion failed after max retries for {state.get('video_url', 'Unknown URL')}.")
        return END
        
    return "analyze"

def build_ingestion_graph():
    """Build and compile the ingestion StateGraph."""
    workflow = StateGraph(IngestionState)
    
    workflow.add_node("fetch", fetch_transcript_node)
    workflow.add_node("analyze", analyze_metadata_node)
    workflow.add_node("validate", validate_schema_node)
    workflow.add_node("index", index_to_vectorstore_node)
    
    workflow.set_entry_point("fetch")
    
    workflow.add_edge("fetch", "analyze")
    workflow.add_edge("analyze", "validate")
    
    workflow.add_conditional_edges(
        "validate",
        check_validity,
        {
            "analyze": "analyze",
            "index": "index",
            END: END
        }
    )
    
    workflow.add_edge("index", END)
    
    return workflow.compile()
