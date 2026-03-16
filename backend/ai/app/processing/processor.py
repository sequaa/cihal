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


class ProcessedContent(BaseModel):
    """Result of content processing."""

    original_text: str
    processed_text: str
    summary: str | None = None
    key_points: list[str] = Field(default_factory=list)
    vocabulary: list[dict] = Field(default_factory=list)
    
    # New metadata fields
    video_category: VideoCategory = Field(default=VideoCategory.GENERAL)
    target_level: str | None = Field(default=None, description="e.g., IM2, IH, AL")
    topic_category: str | None = Field(default=None, description="SURVEY or UNEXPECTED")
    question_type: str | None = Field(default=None, description="e.g., ROLEPLAY, PAST_EXPERIENCE, HABIT_ROUTINE, DESCRIPTION, COMPARISON")
    tags: list[str] = Field(default_factory=list)


OPIC_PROCESSING_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) tutor.
Analyze this YouTube transcript about OPIc preparation and extract structured metadata along with restructured content.

## Input Transcript:
{text}

## Classification Taxonomy (STRICT):
You MUST classify the `video_category` into EXACTLY ONE of these values:
- "STRATEGY": General tips, study methods, high-score strategies.
- "MOCK_EXAM": Practice tests, listening to questions.
- "MODEL_ANSWER": Example scripts, templates, model responses.
- "SCORING_CRITERIA": Explanation of OPIc grading rubric and levels.
- "GENERAL": Vlogs or general English study not fitting the above.

## Task:
1. Identify the video_category based on the taxonomy.
2. Identify the target OPIc level (e.g., AL, IH, IM3, IM2) if mentioned.
3. Identify the `topic_category` (must be SURVEY or UNEXPECTED) if mentioned.
4. Determine the correct `question_type` (PAST_EXPERIENCE, ROLEPLAY, HABIT, DESCRIPTION, COMPARISON)
- Identify relevant `tags` (e.g., "발음", "억양", "유창성", "문법", "콤보질문")
- Assign a `target_level` (IM2, IM3, IH, AL)

### STRICTRULE: OUTPUT FORMAT
- Your output MUST BE ONLY VALID JSON.
- DO NOT include any conversational text, thinking process, or intro/outro sentences like "Here is the analysis..." or "Okay, let's analyze...".
- DO NOT use markdown code blocks (e.g., ```json). Just the raw JSON object.
- If you fail to follow these rules, the system will crash. OUTPUT JSON ONLY.

### Target JSON Structure:
```json
{
  "summary": "2-3 sentence summary of the main topic",
  "processed_text": "The full restructured content with clear sections...",
  "key_points": ["Key point 1", "Key point 2"],
  "vocabulary": [{"term": "phrase", "explanation": "desc"}],
  "video_category": "STRATEGY",
  "topic_category": "SURVEY",
  "target_level": "IH",
  "question_type": "PAST_EXPERIENCE",
  "tags": ["발음", "유창성"],
  "instructor": "Teacher Name"
}
```

## Example Scenarios (Few-shot):
- If transcript says: "오늘 오픽 은행 롤플레이 완벽 대비 템플릿 알려드립니다..."
  -> "video_category": "MODEL_ANSWER", "topic_category": "UNEXPECTED", "question_type": "ROLEPLAY"
- If transcript says: "IH와 AL의 가장 큰 차이점은 퍼즈(Pause)입니다..."
  -> "video_category": "SCORING_CRITERIA", "target_level": "AL"

## Additional Guidelines:
1. Preserve example sentences exactly.
2. Remove filler words.
3. Output MUST be purely JSON without Markdown code formatting (` ``` ` tags)."""


def extract_json(text: str) -> dict:
    """Extract JSON from LLM response."""
    # Remove Qwen3 thinking tags first
    if "</think>" in text:
        text = text.split("</think>")[-1]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)

    # Try direct parsing first
    try:
        return json.loads(text.strip(), strict=False)
    except json.JSONDecodeError:
        pass

    # Try to extract from markdown code block
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            try:
                return json.loads(match.group(1).strip(), strict=False)
            except json.JSONDecodeError:
                pass

    # Try to find JSON object (non-greedy to avoid capturing trailing text)
    # The regex matches the first '{' and the last '}' logically by stepping backward,
    # but a simple approach for LLM output is to find everything from first { to last }.
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
        try:
            return json.loads(text[start_idx:end_idx+1], strict=False)
        except json.JSONDecodeError:
            pass

    raise ValueError("Could not extract valid JSON from response")


def process_content(
    text: str,
    video_title: str | None = None,
    max_retries: int = 3,
) -> ProcessedContent | None:
    """
    Process raw transcript into structured OPIc learning content.

    Args:
        text: Raw transcript text
        video_title: Optional video title for context
        max_retries: Number of retries for JSON parsing failures

    Returns:
        ProcessedContent with structured information, or None on failure
    """
    settings = get_settings()

    if not text or len(text.strip()) < 50:
        logger.warning("Text too short to process")
        return None

    manager = get_model_manager()

    context = ""
    if video_title:
        context = f"Video Title: {video_title}\n\n"

    prompt = OPIC_PROCESSING_PROMPT.format(text=context + text)

    for attempt in range(max_retries):
        try:
            response = manager.generate(
                prompt=prompt,
                max_tokens=settings.llm_max_tokens,
                temperature=0.2,  # Lower temperature for consistent JSON
            )

            data = extract_json(response)

            # Safely parse the enum category
            cat_str = data.get("video_category", "GENERAL")
            try:
                category = VideoCategory(cat_str)
            except ValueError:
                category = VideoCategory.GENERAL

            return ProcessedContent(
                original_text=text,
                processed_text=data.get("processed_text", text),
                summary=data.get("summary"),
                key_points=data.get("key_points", []),
                vocabulary=data.get("vocabulary", []),
                video_category=category,
                target_level=data.get("target_level"),
                topic_category=data.get("topic_category"),
                question_type=data.get("question_type"),
                tags=data.get("tags", []),
            )

        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"JSON parse attempt {attempt + 1} failed: {e}. Raw response: {response[:500]}...")
            if attempt < max_retries - 1:
                continue
            logger.error("All JSON parse attempts failed")
            return None
        except Exception as e:
            logger.error(f"Failed to process content: {e}")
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

        prompt = SIMPLE_PROCESSING_PROMPT.format(text=text)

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
