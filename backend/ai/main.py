"""FastAPI application for OPIc AI Server with YouTube RAG pipeline.

Uses MLX-LM (Qwen3-14B), MLX-Whisper, and BGE-M3 for Apple Silicon optimization.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.orchestrator import get_model_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def idle_check_task():
    """Periodically check and unload idle models."""
    manager = get_model_manager()
    while True:
        await asyncio.sleep(60)  # Check every minute
        if manager.check_idle_timeout():
            logger.info("Models unloaded due to idle timeout")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    from app.worker.queue_consumer import (
        consume_evaluation_queue,
        consume_question_queue,
        consume_indexing_queue,
        consume_channel_queue,
        close_redis,
    )

    logger.info("Starting OPIc AI Server (MLX Native)...")
    manager = get_model_manager()
    logger.info(f"Memory at startup: {manager.get_memory_stats().process_gb:.1f}GB")

    # Start background tasks
    tasks = [
        # asyncio.create_task(idle_check_task()),
        asyncio.create_task(consume_evaluation_queue()),
        asyncio.create_task(consume_question_queue()),
        asyncio.create_task(consume_indexing_queue()),
        asyncio.create_task(consume_channel_queue()),
    ]
    logger.info("Background tasks started: idle checker, evaluation/question/indexing/channel queue consumers")

    yield

    # Cleanup
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await close_redis()
    logger.info("Shutting down OPIc AI Server...")
    manager.unload_all()


app = FastAPI(
    title="OPIc AI Server",
    description="AI Service for OPIc Training with YouTube RAG Pipeline (MLX Native)",
    version="0.3.0",
    lifespan=lifespan,
)

# CORS middleware for admin dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ Health Check ============


class HealthCheck(BaseModel):
    status: str = "ok"
    version: str = "0.3.0"


class ModelStatus(BaseModel):
    llm_loaded: bool
    llm_model: str | None
    embeddings_loaded: bool
    embedding_model: str | None
    memory: dict
    idle_seconds: float


@app.get("/", response_model=HealthCheck)
def health_check():
    return HealthCheck()


@app.get("/api/v1/hello")
def hello_world():
    return {"message": "Hello from OPIc AI Server (MLX Native)!"}


@app.get("/api/v1/status", response_model=ModelStatus)
def get_status():
    """Get current model status and memory usage."""
    manager = get_model_manager()
    return manager.get_status()


@app.post("/api/v1/models/unload")
def unload_models():
    """Manually unload all models to free memory."""
    manager = get_model_manager()
    manager.unload_all()
    return {"status": "ok", "message": "All models unloaded"}


# ============ YouTube Ingestion ============


class IngestRequest(BaseModel):
    url: str = Field(..., description="YouTube URL or video ID")
    process: bool = Field(True, description="Whether to process content with LLM")
    languages: list[str] = Field(
        default=["en", "ko"], description="Preferred languages for transcript"
    )


class IngestResponse(BaseModel):
    video_id: str
    status: str
    extraction_method: str | None = None
    raw_chunks: int = 0
    processed_chunks: int = 0
    title: str | None = None
    channel: str | None = None
    error: str | None = None


@app.post("/api/v1/youtube/ingest", response_model=IngestResponse)
async def ingest_video(request: IngestRequest):
    """Ingest a single YouTube video into RAG system."""
    from app.ingestion.pipeline import ingest_video as do_ingest

    manager = get_model_manager()

    # Use GPU lock for the entire ingestion process
    async with manager.gpu_lock:
        result = do_ingest(
            url_or_id=request.url,
            process_content_flag=request.process,
            languages=request.languages,
        )

        # Clear whisper cache after STT
        manager.unload_whisper()

    return IngestResponse(
        video_id=result.video_id,
        status=result.status.value,
        extraction_method=result.extraction_method.value if result.extraction_method else None,
        raw_chunks=result.raw_chunks,
        processed_chunks=result.processed_chunks,
        title=result.title,
        channel=result.channel,
        error=result.error,
    )


class BatchIngestRequest(BaseModel):
    urls: list[str] = Field(..., description="List of YouTube URLs or video IDs")
    process: bool = Field(True, description="Whether to process content with LLM")
    languages: list[str] = Field(
        default=["en", "ko"], description="Preferred languages for transcript"
    )


class BatchIngestResponse(BaseModel):
    total: int
    completed: int
    failed: int
    results: list[IngestResponse]


@app.post("/api/v1/youtube/ingest/batch", response_model=BatchIngestResponse)
async def ingest_batch(request: BatchIngestRequest):
    """Ingest multiple YouTube videos."""
    from app.ingestion.pipeline import ingest_batch as do_batch

    manager = get_model_manager()

    # Use GPU lock for the entire batch process
    async with manager.gpu_lock:
        results = do_batch(
            urls_or_ids=request.urls,
            process_content_flag=request.process,
            languages=request.languages,
        )

        # Clear whisper cache after STT
        manager.unload_whisper()

    responses = [
        IngestResponse(
            video_id=r.video_id,
            status=r.status.value,
            extraction_method=r.extraction_method.value if r.extraction_method else None,
            raw_chunks=r.raw_chunks,
            processed_chunks=r.processed_chunks,
            title=r.title,
            channel=r.channel,
            error=r.error,
        )
        for r in results
    ]

    completed = sum(1 for r in results if r.status.value == "completed")
    failed = sum(1 for r in results if r.status.value == "failed")

    return BatchIngestResponse(
        total=len(results),
        completed=completed,
        failed=failed,
        results=responses,
    )


# ============ RAG Search ============


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    k: int = Field(5, ge=1, le=20, description="Number of results")
    content_type: str | None = Field(
        None, description="Filter by content type: 'raw' or 'processed'"
    )


class SearchResult(BaseModel):
    content: str
    score: float
    video_id: str | None = None
    title: str | None = None
    content_type: str | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


@app.post("/api/v1/rag/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """Search for similar content in vector store."""
    from app.rag.vector_store import search as do_search
    from app.processing.processor import ContentType

    content_type = None
    if request.content_type:
        try:
            content_type = ContentType(request.content_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid content_type: {request.content_type}",
            )

    manager = get_model_manager()

    # Embedding search uses GPU lock
    async with manager.gpu_lock:
        results = do_search(request.query, k=request.k, content_type=content_type)

    return SearchResponse(
        query=request.query,
        results=[
            SearchResult(
                content=doc.page_content[:500],
                score=score,
                video_id=doc.metadata.get("video_id"),
                title=doc.metadata.get("title"),
                content_type=doc.metadata.get("content_type"),
            )
            for doc, score in results
        ],
    )


class QueryRequest(BaseModel):
    question: str = Field(..., description="Question to ask")
    k: int = Field(3, ge=1, le=10, description="Number of sources to retrieve")
    content_type: str | None = Field(
        None, description="Filter by content type: 'raw' or 'processed'"
    )


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]


@app.post("/api/v1/rag/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Query the RAG system with a question."""
    from app.rag.chain import query_async
    from app.processing.processor import ContentType

    content_type = None
    if request.content_type:
        try:
            content_type = ContentType(request.content_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid content_type: {request.content_type}",
            )

    result = await query_async(request.question, k=request.k, content_type=content_type)

    return QueryResponse(
        question=result.query,
        answer=result.answer,
        sources=result.sources,
    )


# ============ Transcription ============


class TranscribeRequest(BaseModel):
    audio_path: str = Field(..., description="Path to audio file")


class TranscribeResponse(BaseModel):
    text: str
    elapsed_seconds: float
    model: str
    word_count: int


@app.post("/api/v1/transcribe", response_model=TranscribeResponse)
async def transcribe(request: TranscribeRequest):
    """Transcribe audio file using MLX Whisper."""
    from app.youtube.stt import transcribe_audio_async

    result = await transcribe_audio_async(request.audio_path)

    if result is None:
        raise HTTPException(status_code=400, detail="Transcription failed")

    return TranscribeResponse(
        text=result.text,
        elapsed_seconds=result.elapsed_seconds,
        model=result.model,
        word_count=result.word_count,
    )


# ============ Speech Evaluation ============


class EvaluateRequest(BaseModel):
    audio_path: str = Field(..., description="Path to audio file")
    question: str = Field(..., description="The OPIc question being answered")
    target_level: str = Field("IH", description="Target OPIc level (IM1, IM2, IM3, IH, AL)")
    use_ensemble: bool = Field(False, description="Use ensemble evaluation for reliability")
    quick_mode: bool = Field(False, description="Quick mode (STT + fluency only)")


class EvaluateResponse(BaseModel):
    transcript: str
    grade: str
    confidence: float
    scores: dict
    feedback: str
    sources: list[dict]
    analysis_time: float
    is_reliable: bool | None = None  # For ensemble mode


@app.post("/api/v1/evaluate", response_model=EvaluateResponse)
async def evaluate_response(request: EvaluateRequest):
    """
    Evaluate an OPIc speaking response.

    This endpoint performs:
    1. Speech-to-text transcription
    2. Fluency analysis (WPM, pauses, filler words)
    3. Pronunciation evaluation (GOP scores)
    4. Prosody analysis (pitch, rhythm)
    5. Grade prediction based on rubric
    6. LLM-generated feedback with RAG context
    """
    import tempfile
    from pathlib import Path

    from app.speech.analyzer import get_speech_analyzer
    from app.evaluation.scorer import get_scorer
    from app.evaluation.feedback_generator import get_feedback_generator
    from app.evaluation.ensemble import get_ensemble_evaluator
    from app.rag.chain import format_docs
    from app.rag.vector_store import search_simple

    manager = get_model_manager()
    audio_path = Path(request.audio_path)

    if not audio_path.exists():
        raise HTTPException(status_code=400, detail=f"Audio file not found: {audio_path}")

    async with manager.gpu_lock:
        # Step 1: Speech analysis
        analyzer = get_speech_analyzer()

        if request.quick_mode:
            analysis = analyzer.analyze_quick(str(audio_path))
        else:
            analysis = analyzer.analyze(str(audio_path))

        if analysis is None:
            raise HTTPException(status_code=500, detail="Speech analysis failed")

        # Step 2: Score normalization and grade prediction
        scorer = get_scorer()
        grade_result = scorer.evaluate(analysis)

        # Step 3: RAG search for relevant context
        search_query = f"{request.target_level} {request.question} 피드백 tips"
        rag_docs = search_simple(search_query, k=3)
        rag_context = format_docs(rag_docs) if rag_docs else ""

        # Step 4: Generate feedback
        sources = [
            {
                "title": doc.metadata.get("title"),
                "video_id": doc.metadata.get("video_id"),
                "content_type": doc.metadata.get("content_type"),
            }
            for doc in rag_docs
        ]

        if request.use_ensemble:
            # Ensemble evaluation for reliability
            ensemble = get_ensemble_evaluator()
            result = ensemble.evaluate(
                grade_result=grade_result,
                transcript=analysis.transcript,
                question=request.question,
                target_level=request.target_level,
                rag_context=rag_context,
            )

            return EvaluateResponse(
                transcript=analysis.transcript,
                grade=result.final_grade,
                confidence=result.confidence,
                scores=result.scores,
                feedback=result.feedback,
                sources=sources,
                analysis_time=analysis.analysis_time,
                is_reliable=result.is_reliable,
            )
        else:
            # Single evaluation (faster)
            feedback_gen = get_feedback_generator()
            feedback_result = feedback_gen.generate(
                grade_result=grade_result,
                transcript=analysis.transcript,
                question=request.question,
                target_level=request.target_level,
                rag_context=rag_context,
            )

            return EvaluateResponse(
                transcript=analysis.transcript,
                grade=grade_result.grade,
                confidence=grade_result.confidence,
                scores=grade_result.scores.to_dict(),
                feedback=feedback_result.feedback,
                sources=sources,
                analysis_time=analysis.analysis_time,
            )


@app.post("/api/v1/evaluate/upload")
async def evaluate_uploaded_audio(
    audio: UploadFile = File(..., description="Audio file to evaluate"),
    question: str = Form(..., description="The OPIc question being answered"),
    target_level: str = Form("IH", description="Target OPIc level"),
    use_ensemble: bool = Form(False, description="Use ensemble evaluation"),
    quick_mode: bool = Form(False, description="Quick mode"),
):
    """
    Evaluate an uploaded audio file.

    Same as /evaluate but accepts file upload instead of path.
    """
    import tempfile
    from pathlib import Path

    # Save uploaded file to temp location
    suffix = Path(audio.filename).suffix if audio.filename else ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        request = EvaluateRequest(
            audio_path=tmp_path,
            question=question,
            target_level=target_level,
            use_ensemble=use_ensemble,
            quick_mode=quick_mode,
        )
        return await evaluate_response(request)
    finally:
        # Clean up temp file
        import os
        os.unlink(tmp_path)


# ============ RAG-based Evaluation (v2) ============


class EvaluateV2Request(BaseModel):
    audio_path: str = Field(..., description="Path to audio file")
    question: str = Field(..., description="The OPIc question being answered")
    target_level: str = Field("IH", description="Target OPIc level (IM1, IM2, IM3, IH, AL)")
    use_ensemble: bool = Field(False, description="Use ensemble evaluation for reliability")


class EvaluateV2Response(BaseModel):
    transcript: str
    grade: str
    confidence: float
    scores: dict
    feedback: str
    strengths: list[str]
    weaknesses: list[str]
    tips: list[str]
    is_ensemble: bool
    rag_document_count: int
    analysis_time: float


@app.post("/api/v1/evaluate/v2", response_model=EvaluateV2Response)
async def evaluate_response_v2(request: EvaluateV2Request):
    """
    RAG + LLM integrated OPIc evaluation (v2).

    This endpoint uses CRAG (Corrective RAG) workflow to:
    1. Retrieve relevant OPIc evaluation criteria from vector store
    2. Verify document relevance and re-query if needed
    3. Combine speech analysis with RAG context for comprehensive evaluation

    Features:
    - Dynamic evaluation using retrieved OPIc criteria
    - CRAG ensures relevant documents are used
    - Ensemble mode for higher reliability (3 evaluations with majority vote)
    - Detailed feedback with strengths, weaknesses, and tips
    """
    import time
    from pathlib import Path

    from app.speech.analyzer import get_speech_analyzer
    from app.evaluation.rag_evaluator import evaluate_with_rag

    manager = get_model_manager()
    audio_path = Path(request.audio_path)

    if not audio_path.exists():
        raise HTTPException(status_code=400, detail=f"Audio file not found: {audio_path}")

    start_time = time.time()

    async with manager.gpu_lock:
        # Step 1: Speech analysis
        analyzer = get_speech_analyzer()
        analysis = analyzer.analyze(str(audio_path))

        if analysis is None:
            raise HTTPException(status_code=500, detail="Speech analysis failed")

        # Step 2: Convert analysis to dict for RAG evaluator
        speech_analysis_dict = {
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

        # Step 3: RAG-based evaluation
        result = evaluate_with_rag(
            transcript=analysis.transcript,
            question=request.question,
            speech_analysis=speech_analysis_dict,
            target_level=request.target_level,
            use_ensemble=request.use_ensemble,
        )

    total_time = time.time() - start_time

    return EvaluateV2Response(
        transcript=analysis.transcript,
        grade=result.grade,
        confidence=result.confidence,
        scores=result.scores,
        feedback=result.feedback,
        strengths=result.strengths,
        weaknesses=result.weaknesses,
        tips=result.tips,
        is_ensemble=result.is_ensemble,
        rag_document_count=len(result.rag_documents),
        analysis_time=round(total_time, 2),
    )


@app.post("/api/v1/evaluate/v2/upload")
async def evaluate_uploaded_audio_v2(
    audio: UploadFile = File(..., description="Audio file to evaluate"),
    question: str = Form(..., description="The OPIc question being answered"),
    target_level: str = Form("IH", description="Target OPIc level"),
    use_ensemble: bool = Form(False, description="Use ensemble evaluation"),
):
    """
    RAG + LLM integrated evaluation with file upload.

    Same as /evaluate/v2 but accepts file upload instead of path.
    """
    import tempfile
    from pathlib import Path

    # Save uploaded file to temp location
    suffix = Path(audio.filename).suffix if audio.filename else ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        request = EvaluateV2Request(
            audio_path=tmp_path,
            question=question,
            target_level=target_level,
            use_ensemble=use_ensemble,
        )
        return await evaluate_response_v2(request)
    finally:
        # Clean up temp file
        import os
        os.unlink(tmp_path)


class QuickFeedbackRequest(BaseModel):
    audio_path: str = Field(..., description="Path to audio file")


class QuickFeedbackResponse(BaseModel):
    transcript: str
    wpm: float | None
    pause_count: int | None
    filler_count: int | None
    fluency_score: float | None
    feedback: str
    analysis_time: float


@app.post("/api/v1/evaluate/quick", response_model=QuickFeedbackResponse)
async def quick_feedback(request: QuickFeedbackRequest):  # noqa: F811
    """
    Get quick feedback for real-time practice.

    Only performs STT + fluency analysis (no pronunciation/prosody).
    Useful for immediate feedback during practice sessions.
    """
    from pathlib import Path
    from app.speech.analyzer import get_speech_analyzer
    from app.evaluation.scorer import get_scorer
    from app.evaluation.feedback_generator import get_feedback_generator

    manager = get_model_manager()
    audio_path = Path(request.audio_path)

    if not audio_path.exists():
        raise HTTPException(status_code=400, detail=f"Audio file not found: {audio_path}")

    async with manager.gpu_lock:
        analyzer = get_speech_analyzer()
        analysis = analyzer.analyze_quick(str(audio_path))

        if analysis is None:
            raise HTTPException(status_code=500, detail="Analysis failed")

        # Generate template-based quick feedback
        scorer = get_scorer()
        scores = scorer.normalize_scores(analysis)
        grade = scorer.predict_grade(scores)

        feedback_gen = get_feedback_generator()
        quick_feedback_text = feedback_gen.generate_quick_feedback(scores, grade)

        fluency = analysis.fluency

        return QuickFeedbackResponse(
            transcript=analysis.transcript,
            wpm=fluency.wpm if fluency else None,
            pause_count=fluency.pause_count if fluency else None,
            filler_count=fluency.filler_count if fluency else None,
            fluency_score=fluency.fluency_score if fluency else None,
            feedback=quick_feedback_text,
            analysis_time=analysis.analysis_time,
        )


# ============ Question Generation ============


class GenerateQuestionRequest(BaseModel):
    topic: str = Field(..., description="Question topic (e.g., '여행', '음악')")
    topic_category: str = Field("survey", description="Topic category: survey, unexpected")
    level: str = Field("IH", description="Difficulty level: IM1, IM2, IM3, IH, AL")
    question_type: str = Field(
        "past_experience",
        description="Question type: self_introduction, description, habit_routine, past_experience, comparison, roleplay",
    )


class GeneratedQuestionResponse(BaseModel):
    question_text: str
    question_text_ko: str
    topic_category: str
    topic: str
    question_type: str
    difficulty_level: str
    follow_up_questions: list[str]
    sample_answer_outline: str
    key_expressions: list[str]


@app.post("/api/v1/questions/generate", response_model=GeneratedQuestionResponse)
async def generate_question(request: GenerateQuestionRequest):
    """
    Generate a single OPIc question.

    Uses LLM to create an authentic OPIc-style question based on
    the specified topic, difficulty level, and question type.
    """
    from app.question.models import (
        QuestionType,
        TopicCategory,
    )
    from app.question.generator import generate_questions_crag

    # Basic validation for level string
    valid_levels = {"IM1", "IM2", "IM3", "IH", "AL"}
    if request.level not in valid_levels:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid level: {request.level}. Must be one of: {valid_levels}",
        )

    # Validate question type
    try:
        q_type = QuestionType(request.question_type)
    except ValueError:
        valid_types = [t.value for t in QuestionType]
        raise HTTPException(
            status_code=400,
            detail=f"Invalid question_type: {request.question_type}. Must be one of: {valid_types}",
        )

    # Validate topic category
    try:
        t_cat = TopicCategory(request.topic_category)
    except ValueError:
        valid_cats = [c.value for c in TopicCategory]
        raise HTTPException(
            status_code=400,
            detail=f"Invalid topic_category: {request.topic_category}. Must be one of: {valid_cats}",
        )

    manager = get_model_manager()

    async with manager.gpu_lock:
        questions = await generate_questions_crag(
            topic=request.topic,
            question_type=q_type,
            count=1,
            topic_category=t_cat
        )

    if not questions:
        raise HTTPException(status_code=500, detail="Failed to generate question")

    question = questions[0]
    return GeneratedQuestionResponse(
        **question.model_dump(),
        difficulty_level=request.level,
        topic_category=request.topic_category
    )


class BatchGenerateRequest(BaseModel):
    topic: str = Field(..., description="Question topic")
    level: str = Field("IH", description="Difficulty level: IM1, IM2, IM3, IH, AL")
    count: int = Field(3, ge=1, le=7, description="Number of questions (1-7)")


class BatchGenerateResponse(BaseModel):
    topic: str
    level: str
    count: int
    questions: list[GeneratedQuestionResponse]


@app.post("/api/v1/questions/generate/batch", response_model=BatchGenerateResponse)
async def generate_questions_batch(request: BatchGenerateRequest):
    """
    Generate multiple diverse OPIc questions.

    Generates a batch of questions with varied question types
    for comprehensive practice sessions.
    """
    from app.question.models import QuestionType
    from app.question.generator import generate_questions_crag

    # Basic validation for level string
    valid_levels = {"IM1", "IM2", "IM3", "IH", "AL"}
    if request.level not in valid_levels:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid level: {request.level}. Must be one of: {valid_levels}",
        )

    manager = get_model_manager()

    async with manager.gpu_lock:
        # In a real scenario, we'd use diverse types, but for now using default
        questions = await generate_questions_crag(
            topic=request.topic,
            question_type=QuestionType.PAST_EXPERIENCE, # Default for legacy
            count=request.count
        )

    return BatchGenerateResponse(
        topic=request.topic,
        level=request.level,
        count=len(questions),
        questions=[GeneratedQuestionResponse(
            **q.model_dump(),
            difficulty_level=request.level,
            topic_category="survey"
        ) for q in questions],
    )


class TopicsResponse(BaseModel):
    topics: list[str]


@app.get("/api/v1/questions/topics", response_model=TopicsResponse)
def get_available_topics():
    """Get list of available topics for question generation."""
    from app.question import AVAILABLE_TOPICS

    return TopicsResponse(topics=AVAILABLE_TOPICS)


class QuestionTypesResponse(BaseModel):
    types: list[dict]


@app.get("/api/v1/questions/types", response_model=QuestionTypesResponse)
def get_question_types():
    """Get list of available question types with descriptions."""
    from app.question import QuestionType

    type_descriptions = {
        "self_introduction": "자기소개 - Personal background and interests",
        "description": "묘사 - Describe places, people, or things",
        "habit_routine": "습관/루틴 - Regular activities and routines",
        "past_experience": "과거 경험 - Memorable past experiences",
        "comparison": "비교 - Compare things, places, or time periods",
        "roleplay": "롤플레이 - Problem-solving scenarios",
        "unexpected": "돌발 - Unusual situations or hypotheticals",
    }

    return QuestionTypesResponse(
        types=[
            {"value": t.value, "description": type_descriptions.get(t.value, "")}
            for t in QuestionType
        ]
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
