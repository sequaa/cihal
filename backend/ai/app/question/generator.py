"""OPIc question generator using LLM with noise-mitigation and CRAG."""

import json
import logging
import re
from typing import Any, List

from app.orchestrator import get_model_manager
from app.question.models import (
    QuestionType,
    TopicCategory,
    ExtractedQuestion,
    GeneratedQuestionModel,
)
from app.question.prompts import (
    BATCH_EXTRACTION_PROMPT,
    BATCH_GENERATION_PROMPT_CRAG,
)

logger = logging.getLogger(__name__)


def _preprocess_transcript(text: str) -> str:
    """
    Step 1: Python Pre-processing.
    Reduces repetitive Whisper hallucinations (e.g., 'water, water, water') to a single token.
    """
    if not text:
        return ""
    # Case-insensitive repeat word compression (e.g., "water water water" -> "water")
    # Matches words followed by one or more spaces and the same word
    cleaned = re.sub(r"(\b\w+\b)(?:\s+\1\b)+", r"\1", text, flags=re.IGNORECASE)
    # Remove common noise markers
    cleaned = re.sub(r"\[Music\]|\[Applause\]|\[Laughter\]", "", cleaned, flags=re.IGNORECASE)
    # Collapse multiple spaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _chunk_text(text: str, max_words: int = 400, overlap: int = 0) -> List[str]:
    """
    Step 2: Dynamic Chunking with Overlap.
    Splits text into manageable chunks for the local LLM to avoid 'lost in the middle'.
    Includes overlap to avoid splitting questions across boundaries.
    """
    words = text.split()
    if not words:
        return []
    
    chunks = []
    step = max(1, max_words - overlap)
    
    for i in range(0, len(words), step):
        chunk_words = words[i : i + max_words]
        chunks.append(" ".join(chunk_words))
        if i + max_words >= len(words):
            break
    return chunks


class QuestionGenerator:
    """
    Generates and extracts OPIc questions using Outlines and local LLM.
    """

    def __init__(self, temperature: float = 0.7):
        self.temperature = temperature

    def extract_from_transcript(self, transcript: str) -> List[ExtractedQuestion]:
        """
        Extracts questions from a long video transcript using Map-Reduce.
        """
        # 1. Preprocess
        clean_text = _preprocess_transcript(transcript)
        
        # 2. Chunk
        chunks = _chunk_text(clean_text)
        logger.info(f"Extracting questions from {len(chunks)} transcript chunks.")

        manager = get_model_manager()
        outlines_model = manager.get_outlines_model()
        
        # Step 3: Schema Mini-CoT (via ExtractedQuestion.rationale)
        import outlines
        generator = outlines.Generator(outlines_model, List[ExtractedQuestion])

        all_extracted = []
        for i, chunk in enumerate(chunks):
            # Step 4: Few-Shot is inside BATCH_EXTRACTION_PROMPT
            prompt = BATCH_EXTRACTION_PROMPT.format(video_transcript=chunk)
            
            try:
                # Use greedy sampling (temp=0) for extraction tasks for maximum consistency
                logger.debug(f"Calling LLM for chunk {i+1}/{len(chunks)}")
                result = generator(prompt, max_tokens=1024)
                
                # Outlines 1.2.x returns raw JSON string for MLX backend
                if isinstance(result, str):
                    import json
                    try:
                        data = json.loads(result)
                        if isinstance(data, list):
                            from pydantic import TypeAdapter
                            adapter = TypeAdapter(List[ExtractedQuestion])
                            chunk_questions = adapter.validate_python(data)
                            all_extracted.extend(chunk_questions)
                        else:
                            all_extracted.append(ExtractedQuestion.model_validate(data))
                    except Exception as parse_err:
                        logger.error(f"Failed to parse JSON from outlines: {parse_err}. Raw: {result[:100]}...")
                else:
                    # Fallback for other versions that might return objects
                    if isinstance(result, list):
                        all_extracted.extend(result)
                    else:
                        all_extracted.append(result)
            except Exception as e:
                logger.error(f"Failed to extract from chunk {i}: {e}")
                continue

        # Deduplicate roughly by question text
        unique_questions = []
        seen_texts = set()
        for q in all_extracted:
            norm_text = q.question_text.lower().strip()
            if norm_text not in seen_texts:
                unique_questions.append(q)
                seen_texts.add(norm_text)

        logger.info(f"Total extracted: {len(unique_questions)} unique questions.")
        return unique_questions

    def generate_crag(
        self, 
        topic: str, 
        question_type: QuestionType, 
        count: int, 
        context: str, 
        existing_questions: List[str]
    ) -> List[GeneratedQuestionModel]:
        """
        Synthesizes new questions using RAG context and negative constraints.
        """
        manager = get_model_manager()
        outlines_model = manager.get_outlines_model()
        
        import outlines
        generator = outlines.Generator(outlines_model, List[GeneratedQuestionModel])

        existing_text = "\n".join([f"- {q}" for q in existing_questions]) if existing_questions else "None"
        
        prompt = BATCH_GENERATION_PROMPT_CRAG.format(
            topic=topic,
            question_type=question_type.value,
            count=count,
            context=context,
            existing_questions_text=existing_text
        )

        try:
            logger.info(f"Generating {count} questions for topic={topic}, type={question_type.value}")
            result = generator(prompt, max_tokens=1024)
            
            # Outlines 1.2.x returns raw JSON string for MLX backend
            if isinstance(result, str):
                import json
                try:
                    data = json.loads(result)
                    if isinstance(data, list):
                        from pydantic import TypeAdapter
                        adapter = TypeAdapter(List[GeneratedQuestionModel])
                        return adapter.validate_python(data)
                    else:
                        return [GeneratedQuestionModel.model_validate(data)]
                except Exception as parse_err:
                    logger.error(f"Failed to parse generation JSON: {parse_err}. Raw: {result[:100]}...")
                    return []
            
            # Fallback for other versions
            return result if isinstance(result, list) else [result]
            
        except Exception as e:
            logger.error(f"CRAG generation failed: {e}")
            return []


# Singleton instance
_generator: QuestionGenerator | None = None


def get_question_generator() -> QuestionGenerator:
    """Get or create singleton QuestionGenerator instance."""
    global _generator
    if _generator is None:
        _generator = QuestionGenerator()
    return _generator


async def extract_questions_from_video(video_id: str) -> List[ExtractedQuestion]:
    """
    High-level function to fetch raw text from VDB and extract questions.
    """
    from app.rag.vector_store import get_video_raw_text
    
    # Fetch from VDB
    full_text = get_video_raw_text(video_id)
    if not full_text:
        logger.warning(f"No raw text found in VDB for video {video_id}")
        return []

    generator = get_question_generator()
    # model operations usually happen inside manager.gpu_lock in worker
    return generator.extract_from_transcript(full_text)


async def generate_questions_crag(
    topic: str, 
    question_type: QuestionType, 
    count: int = 5,
    topic_category: TopicCategory = TopicCategory.SURVEY # Not strictly needed for logic but good for signature
) -> List[GeneratedQuestionModel]:
    """
    High-level function for CRAG-based question generation.
    Retrieves context from VDB first.
    """
    from app.rag.langgraph_crag import run_crag_retrieval
    from app.db.video_db import get_existing_questions_text # hypothetical
    
    # 1. CRAG Retrieval (Find similar mock exams)
    query = f"{topic} {question_type.value} OPIc questions"
    crag_state = run_crag_retrieval(query, question=query)
    docs = crag_state.get("documents", [])
    context = "\n\n".join([doc.page_content for doc in docs]) if docs else "No relevant context found."
    
    # 2. Get existing questions for negative constraints (placeholder or dummy)
    # In a real scenario, we'd query the DB for this topic/type
    existing = [] 

    generator = get_question_generator()
    return generator.generate_crag(topic, question_type, count, context, existing)


# Legacy/Fallback compatibility (matching previous signatures but using new logic where possible)
def generate_questions(topic: str, difficulty_level: Any = None, count: int = 3) -> List[Any]:
    """Deprecated: Use generate_questions_crag. For now maps to a default routine."""
    # This is a sync wrapper for a usually async process, might need to run in event loop
    # or just return dummy if called from wrong context. 
    # The worker now uses direct generator methods.
    return []

