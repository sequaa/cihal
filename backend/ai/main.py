"""FastAPI application for OPIc AI Server with YouTube RAG pipeline.

Uses MLX-LM (Qwen3-14B), MLX-Whisper, and BGE-M3 for Apple Silicon optimization.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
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
    logger.info("Starting OPIc AI Server (MLX Native)...")
    manager = get_model_manager()
    logger.info(f"Memory at startup: {manager.get_memory_stats().process_gb:.1f}GB")

    # Start background idle check task
    task = asyncio.create_task(idle_check_task())
    logger.info("Idle timeout checker started (5 min timeout)")

    yield

    # Cleanup
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    logger.info("Shutting down OPIc AI Server...")
    manager.unload_all()


app = FastAPI(
    title="OPIc AI Server",
    description="AI Service for OPIc Training with YouTube RAG Pipeline (MLX Native)",
    version="0.3.0",
    lifespan=lifespan,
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
