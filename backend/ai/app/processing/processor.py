"""Content processor using MLX-LM for text structuring and summarization."""

import json
import logging
import re
from enum import Enum

from pydantic import BaseModel, Field
from enum import Enum

from app.config import get_settings
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)


class ContentType(str, Enum):
    """Type of content stored."""

    RAW = "raw"
    PROCESSED = "processed"


class VideoCategory(str, Enum):
    """Category of the OPIc video content."""

    STRATEGY = "STRATEGY"
    MOCK_EXAM = "MOCK_EXAM"
    MODEL_ANSWER = "MODEL_ANSWER"
    SCORING_CRITERIA = "SCORING_CRITERIA"
    GENERAL = "GENERAL"


class MetadataExtraction(BaseModel):
    """Internal model for metadata extraction using Outlines."""
    
    video_category: VideoCategory = Field(default=VideoCategory.GENERAL)
    target_level: str | None = Field(default=None, max_length=20, description="e.g., IM2, IH, AL")
    topic_category: str | None = Field(default=None, max_length=30, description="SURVEY or UNEXPECTED")
    question_type: str | None = Field(default=None, max_length=50, description="e.g., ROLEPLAY, PAST_EXPERIENCE, HABIT_ROUTINE, DESCRIPTION, COMPARISON")
    tags: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="e.g., ['발음', '유창성'], 최대 5개의 핵심 키워드")
    instructor: str | None = Field(default=None, max_length=100)


class ProcessedContent(BaseModel):
    """Result of content processing (Lightweight metadata extraction)."""

    original_text: str
    
    # Metadata fields
    video_category: VideoCategory = Field(default=VideoCategory.GENERAL)
    target_level: str | None = Field(default=None, description="e.g., IM2, IH, AL")
    topic_category: str | None = Field(default=None, description="SURVEY or UNEXPECTED")
    question_type: str | None = Field(default=None, description="e.g., ROLEPLAY, PAST_EXPERIENCE, HABIT_ROUTINE, DESCRIPTION, COMPARISON")
    tags: list[str] = Field(default_factory=list)
    instructor: str | None = Field(default=None)


OPIC_SYSTEM_INSTRUCTIONS = """You are an expert OPIc (Oral Proficiency Interview - Computer) tutor.
Analyze the provided YouTube transcript and extract structured metadata.

## Classification Taxonomy (STRICT):
You MUST classify the `video_category` into EXACTLY ONE:
- "STRATEGY": General tips, study methods, high-score strategies.
- "MOCK_EXAM": Practice tests, listening to questions.
- "MODEL_ANSWER": Example scripts, templates, model responses.
- "SCORING_CRITERIA": Explanation of OPIc grading rubric and levels.
- "GENERAL": Vlogs or general English study not fitting the above.

## Task:
1. Identify the `video_category`.
2. Identify the `target_level` (AL, IH, IM3, IM2, IM1, IL, NH, NM, NL).
3. Identify the `topic_category` (SURVEY or UNEXPECTED).
4. Determine the `question_type` (PAST_EXPERIENCE, ROLEPLAY, HABIT, DESCRIPTION, COMPARISON).
5. Identify a few high-level `tags` (e.g., "발음", "유창성").
6. Identify the `instructor` name.

### STRICT RULE: OUTPUT FORMAT
- Your output MUST BE ONLY RAW JSON.
- DO NOT INCLUDE ANY THINKING PROCESS, CONVERSATION, OR MARKDOWN BLOCKS.
- NO extra fields.
- FIELDS LIKE `target_level`, `topic_category`, and `question_type` MUST BE FILLED if present in text, otherwise set to null.
"""

OPIC_USER_TEMPLATE = """Please analyze this transcript and output the JSON metadata:

Video Information: {context}
Transcript: 
{text}
"""


def process_content(
    text: str,
    video_title: str | None = None,
    max_retries: int = 3,
) -> ProcessedContent | None:
    """
    Process raw transcript into structured OPIc learning content using Outlines for structured generation.

    Args:
        text: Raw transcript text
        video_title: Optional video title for context
        max_retries: Number of retries (Outlines usually succeeds in 1 attempt)

    Returns:
        ProcessedContent with structured information, or None on failure
    """
    if not text or len(text.strip()) < 50:
        logger.warning("Text too short to process")
        return None

    manager = get_model_manager()
    
    # Get Outlines model wrapper
    try:
        model = manager.get_outlines_model()
    except Exception as e:
        logger.error(f"Failed to load outlines model: {e}")
        return None

    import outlines

    context = ""
    if video_title:
        context = f"Video Title: {video_title}\n"

    # Truncate text for metadata extraction
    max_input_chars = 10000
    truncated_text = text[:max_input_chars]
    if len(text) > max_input_chars:
        truncated_text += "... (truncated for metadata extraction)"

    user_content = OPIC_USER_TEMPLATE.format(context=context, text=truncated_text)
    
    # Use Chat Template with 'enable_thinking=False' to disable reasoning tokens
    _, tokenizer = manager.load_llm()
    messages = [
        {"role": "system", "content": OPIC_SYSTEM_INSTRUCTIONS},
        {"role": "user", "content": user_content}
    ]
    full_prompt = tokenizer.apply_chat_template(
        messages, 
        tokenize=False, 
        add_generation_prompt=True,
        chat_template_kwargs={"enable_thinking": False}
    )

    # Create JSON generator using the correct API for v1.2.12
    generator = outlines.Generator(model, output_type=MetadataExtraction)

    for attempt in range(max_retries):
        try:
            # Outlines returns a guaranteed valid JSON string
            response_json = generator(
                full_prompt,
                max_tokens=2048,
            )
            
            # Parse the JSON string into the extraction model
            extraction = MetadataExtraction.model_validate_json(response_json)
            
            # Create final result including the original text
            return ProcessedContent(
                original_text=text,
                **extraction.model_dump()
            )

        except Exception as e:
            logger.warning(f"Outlines generation attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                continue
            logger.error("All Outlines generation attempts failed")
            return None

    return None


SIMPLE_PROCESSING_PROMPT = """Clean up and structure this transcript for readability.

Rules:
1. Remove filler words (um, uh, you know, like)
2. Fix grammatical issues
3. Add paragraph breaks at logical points
4. Keep all important content intact
5. Output only the cleaned text, no explanations

Transcript:
{text}

Cleaned text:"""


def process_content_simple(text: str) -> str | None:
    """
    Simple processing: clean up and structure text without full analysis.

    Useful when you just want cleaner text without the full JSON breakdown.
    """
    if not text or len(text.strip()) < 50:
        return text

    try:
        manager = get_model_manager()

        prompt = SIMPLE_PROCESSING_PROMPT.replace("{text}", text)

        response = manager.generate(
            prompt=prompt,
            max_tokens=len(text) * 2,  # Allow some expansion
            temperature=0.1,
        )

        return response.strip()

    except Exception as e:
        logger.error(f"Failed to process content (simple): {e}")
        return None


async def process_content_async(
    text: str, video_title: str | None = None
) -> ProcessedContent | None:
    """Async version of process_content with GPU lock."""
    import asyncio

    manager = get_model_manager()

    async with manager.gpu_lock:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, process_content, text, video_title)
