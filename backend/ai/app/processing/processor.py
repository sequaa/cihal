"""Content processor using MLX-LM for text structuring and summarization."""

import json
import logging
import re
from dataclasses import dataclass
from enum import Enum

from app.config import get_settings
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)


class ContentType(str, Enum):
    """Type of content stored."""

    RAW = "raw"
    PROCESSED = "processed"


@dataclass
class ProcessedContent:
    """Result of content processing."""

    original_text: str
    processed_text: str
    summary: str | None
    key_points: list[str]
    vocabulary: list[dict]  # [{"term": "...", "explanation": "..."}]


OPIC_PROCESSING_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) tutor.
Analyze this YouTube transcript about OPIc preparation and restructure it for effective learning.

## Input Transcript:
{text}

## Task:
Restructure this content into a well-organized learning material.

## Output Format (respond in this exact JSON structure, no other text):

{{
  "summary": "2-3 sentence summary of the main topic",
  "processed_text": "The full content restructured with clear sections, proper formatting, and improved readability. Keep all important details but organize them logically.",
  "key_points": [
    "Key point 1",
    "Key point 2",
    "Key point 3"
  ],
  "vocabulary": [
    {{"term": "useful phrase or expression", "explanation": "when and how to use it"}},
    {{"term": "another phrase", "explanation": "explanation"}}
  ]
}}

## Guidelines:
1. Keep the content in the original language (English for OPIc content)
2. Identify and highlight useful expressions for OPIc responses
3. Extract practical tips and strategies
4. Organize content by topic/theme if the transcript covers multiple areas
5. Remove filler words, repetitions, and off-topic tangents
6. Preserve example sentences and model answers exactly as given
7. IMPORTANT: Output ONLY valid JSON, no markdown code blocks or explanations"""


def extract_json(text: str) -> dict:
    """Extract JSON from LLM response."""
    # Remove Qwen3 thinking tags first
    if "</think>" in text:
        text = text.split("</think>")[-1]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)

    # Try direct parsing first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Try to extract from markdown code block
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

    # Try to find JSON object
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group())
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

            return ProcessedContent(
                original_text=text,
                processed_text=data.get("processed_text", text),
                summary=data.get("summary"),
                key_points=data.get("key_points", []),
                vocabulary=data.get("vocabulary", []),
            )

        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"JSON parse attempt {attempt + 1} failed: {e}")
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
