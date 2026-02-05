"""Evaluation job handler for queue-based answer evaluation.

Performs speech analysis + CRAG-based evaluation and returns
results as a flat dict for Redis hash storage.
"""

import asyncio
import json
import logging
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.orchestrator import get_model_manager
from app.speech.analyzer import get_speech_analyzer
from app.evaluation.rag_evaluator import evaluate_with_rag

logger = logging.getLogger(__name__)


async def handle_evaluation(job_data: dict) -> dict:
    """Handle an evaluation job and return results as flat dict.

    Args:
        job_data: Job data from Redis queue

    Returns:
        Flat dict suitable for Redis HSET (all values are strings)
    """
    answer_type = job_data.get("answer_type", "AUDIO")
    question_text = job_data.get("question_text", "")
    difficulty_level = job_data.get("difficulty_level", "IH")
    answer_id = job_data.get("answer_id")

    start_time = time.time()
    manager = get_model_manager()

    if answer_type == "AUDIO":
        audio_url = job_data.get("audio_url", "")
        result = await _evaluate_audio(manager, audio_url, question_text, difficulty_level)
    else:
        text_content = job_data.get("text_content", "")
        result = await _evaluate_text(manager, text_content, question_text, difficulty_level)

    total_time = time.time() - start_time
    result["analysis_time"] = str(round(total_time, 2))
    result["answer_id"] = str(answer_id) if answer_id else ""
    result["status"] = "completed"

    return result


async def _evaluate_audio(
    manager, audio_url: str, question_text: str, difficulty_level: str
) -> dict:
    """Evaluate an audio answer.

    Downloads audio from MinIO presigned URL, performs speech analysis,
    then runs CRAG evaluation.
    """
    # Download audio to temp file
    tmp_path = await _download_audio(audio_url)

    try:
        async with manager.gpu_lock:
            # Step 1: Speech analysis
            analyzer = get_speech_analyzer()
            analysis = await asyncio.to_thread(analyzer.analyze, str(tmp_path))

            if analysis is None:
                return _error_result("Speech analysis failed")

            # Step 2: Build speech analysis dict for RAG evaluator
            speech_analysis_dict = _build_speech_analysis_dict(analysis)

            # Step 3: RAG-based evaluation
            rag_result = await asyncio.to_thread(
                evaluate_with_rag,
                transcript=analysis.transcript,
                question=question_text,
                speech_analysis=speech_analysis_dict,
                target_level=difficulty_level,
                use_ensemble=False,
            )

        return _build_result_dict(analysis, rag_result)

    finally:
        # Clean up temp file
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


async def _evaluate_text(
    manager, text_content: str, question_text: str, difficulty_level: str
) -> dict:
    """Evaluate a text answer (no speech analysis needed)."""
    speech_analysis_dict = {
        "transcript": text_content,
        "pronunciation": None,
        "fluency": None,
        "prosody": None,
    }

    async with manager.gpu_lock:
        rag_result = await asyncio.to_thread(
            evaluate_with_rag,
            transcript=text_content,
            question=question_text,
            speech_analysis=speech_analysis_dict,
            target_level=difficulty_level,
            use_ensemble=False,
        )

    return _build_text_result_dict(text_content, rag_result)


async def _download_audio(audio_url: str) -> Path:
    """Download audio from URL to a temporary file."""
    parsed = urlparse(audio_url)
    # Determine extension from URL path
    url_path = parsed.path
    suffix = Path(url_path).suffix if url_path else ".webm"
    if not suffix:
        suffix = ".webm"

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(audio_url)
        response.raise_for_status()

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(response.content)
    tmp.close()

    return Path(tmp.name)


def _build_speech_analysis_dict(analysis) -> dict:
    """Convert SpeechAnalysisResult to dict for RAG evaluator."""
    return {
        "transcript": analysis.transcript,
        "pronunciation": {
            "overall_score": analysis.pronunciation.overall_score
        } if analysis.pronunciation else None,
        "fluency": {
            "wpm": analysis.fluency.wpm,
            "filler_count": analysis.fluency.filler_count,
            "pause_count": analysis.fluency.pause_count,
            "fluency_score": analysis.fluency.fluency_score,
        } if analysis.fluency else None,
        "prosody": {
            "intonation_score": analysis.prosody.intonation_score,
            "pitch_mean": analysis.prosody.pitch_mean,
            "pitch_std": analysis.prosody.pitch_std,
        } if analysis.prosody else None,
    }


def _build_result_dict(analysis, rag_result) -> dict:
    """Build flat result dict from speech analysis + RAG evaluation."""
    scores = rag_result.scores or {}

    return {
        "transcript": analysis.transcript or "",
        "predicted_grade": str(rag_result.grade),
        "confidence": str(round(rag_result.confidence, 2)),
        # Scores
        "pronunciation_score": str(scores.get("pronunciation", 0)),
        "fluency_score": str(scores.get("fluency", 0)),
        "grammar_score": str(scores.get("grammar", 0)),
        "content_score": str(scores.get("content", 0)),
        "structure_score": str(scores.get("structure", 0)),
        # Fluency details from speech analysis
        "wpm": str(analysis.fluency.wpm if analysis.fluency else 0),
        "pause_count": str(analysis.fluency.pause_count if analysis.fluency else 0),
        "filler_count": str(analysis.fluency.filler_count if analysis.fluency else 0),
        # Intonation from prosody
        "intonation_score": str(
            analysis.prosody.intonation_score if analysis.prosody else 0
        ),
        # Weighted average (pronunciation 35% + fluency 35% + intonation 30%)
        "weighted_average": str(round(analysis.composite_score, 1)),
        # LLM feedback
        "feedback": rag_result.feedback or "",
        "strengths": json.dumps(rag_result.strengths or [], ensure_ascii=False),
        "weaknesses": json.dumps(rag_result.weaknesses or [], ensure_ascii=False),
    }


def _build_text_result_dict(text_content: str, rag_result) -> dict:
    """Build flat result dict for text-only evaluation."""
    scores = rag_result.scores or {}

    return {
        "transcript": text_content,
        "predicted_grade": str(rag_result.grade),
        "confidence": str(round(rag_result.confidence, 2)),
        # Scores from LLM evaluation
        "pronunciation_score": "0",
        "fluency_score": str(scores.get("fluency", 0)),
        "grammar_score": str(scores.get("grammar", 0)),
        "content_score": str(scores.get("content", 0)),
        "structure_score": str(scores.get("structure", 0)),
        # No speech analysis for text
        "wpm": "0",
        "pause_count": "0",
        "filler_count": "0",
        "intonation_score": "0",
        "weighted_average": "0",
        # LLM feedback
        "feedback": rag_result.feedback or "",
        "strengths": json.dumps(rag_result.strengths or [], ensure_ascii=False),
        "weaknesses": json.dumps(rag_result.weaknesses or [], ensure_ascii=False),
    }


def _error_result(message: str) -> dict:
    """Build error result dict."""
    return {
        "status": "failed",
        "error": message,
        "transcript": "",
        "predicted_grade": "",
        "confidence": "0",
        "pronunciation_score": "0",
        "fluency_score": "0",
        "grammar_score": "0",
        "content_score": "0",
        "structure_score": "0",
        "wpm": "0",
        "pause_count": "0",
        "filler_count": "0",
        "intonation_score": "0",
        "weighted_average": "0",
        "feedback": message,
        "strengths": "[]",
        "weaknesses": "[]",
    }
