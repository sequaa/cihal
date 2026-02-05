"""Async queue consumers for FastAPI background tasks.

Replaces the separate worker process by running queue consumers
within the FastAPI process, sharing the same ModelManager and GPU lock.
"""

import asyncio
import json
import logging

import redis.asyncio as aioredis

from app.config import get_settings
from app.worker.progress_reporter import ProgressReporter
from app.worker.question_worker import QuestionProgressReporter

logger = logging.getLogger(__name__)

# Shared async Redis connection
_redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get or create shared async Redis connection."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


async def close_redis() -> None:
    """Close shared async Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


# ============ Indexing Queue Consumer ============


async def consume_indexing_queue() -> None:
    """Consume indexing jobs from Redis queue (background task)."""
    logger.info("Indexing queue consumer started")

    while True:
        try:
            r = await get_redis()
            result = await r.brpop("indexing:queue:pending", timeout=5)

            if not result:
                continue

            _, job_data_str = result
            try:
                job_data = json.loads(job_data_str)
            except json.JSONDecodeError:
                logger.error(f"Invalid indexing job data: {job_data_str}")
                continue

            job_id = job_data.get("job_id")
            youtube_url = job_data.get("youtube_url")

            if not job_id or not youtube_url:
                logger.error(f"Missing job_id or youtube_url: {job_data}")
                continue

            await _handle_indexing_job(r, job_id, youtube_url)

        except aioredis.ConnectionError as e:
            logger.error(f"Redis connection error in indexing consumer: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Indexing queue consumer stopping")
            break
        except Exception as e:
            logger.exception(f"Unexpected error in indexing consumer: {e}")
            await asyncio.sleep(1)


async def _handle_indexing_job(r: aioredis.Redis, job_id: str, youtube_url: str) -> None:
    """Handle a single indexing job."""
    from app.ingestion.pipeline import ingest_video, IngestionStatus
    from app.orchestrator import get_model_manager

    logger.info(f"Processing indexing job {job_id}: {youtube_url}")

    # Use sync Redis for progress reporter (it uses sync redis.Redis API)
    sync_redis = _get_sync_redis(r)
    reporter = ProgressReporter(sync_redis, job_id)
    reporter.start(youtube_url)

    manager = get_model_manager()

    try:
        async with manager.gpu_lock:
            result = await asyncio.to_thread(
                ingest_video,
                url_or_id=youtube_url,
                process_content_flag=True,
                progress_callback=reporter.update_progress,
            )

        if result.status == IngestionStatus.COMPLETED:
            reporter.complete(video_title=result.title)
            logger.info(f"Indexing job {job_id} completed")
        else:
            reporter.fail(result.error or "Unknown error")
            logger.error(f"Indexing job {job_id} failed: {result.error}")

    except Exception as e:
        reporter.fail(str(e))
        logger.exception(f"Indexing job {job_id} failed: {e}")
    finally:
        manager.unload_whisper()


# ============ Question Queue Consumer ============


async def consume_question_queue() -> None:
    """Consume question generation jobs from Redis queue (background task)."""
    logger.info("Question queue consumer started")

    while True:
        try:
            r = await get_redis()
            result = await r.brpop("question:queue:pending", timeout=5)

            if not result:
                continue

            _, job_data_str = result
            try:
                job_data = json.loads(job_data_str)
            except json.JSONDecodeError:
                logger.error(f"Invalid question job data: {job_data_str}")
                continue

            job_id = job_data.get("job_id")
            topic = job_data.get("topic")
            level = job_data.get("level")
            count = job_data.get("count", 5)

            if not all([job_id, topic, level]):
                logger.error(f"Missing required fields for question job: {job_data}")
                continue

            await _handle_question_job(r, job_id, topic, level, count)

        except aioredis.ConnectionError as e:
            logger.error(f"Redis connection error in question consumer: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Question queue consumer stopping")
            break
        except Exception as e:
            logger.exception(f"Unexpected error in question consumer: {e}")
            await asyncio.sleep(1)


async def _handle_question_job(
    r: aioredis.Redis, job_id: str, topic: str, level: str, count: int
) -> None:
    """Handle a single question generation job."""
    from app.orchestrator import get_model_manager
    from app.question.generator import generate_questions
    from app.question.models import DifficultyLevel

    logger.info(f"Processing question job {job_id}: topic={topic}, level={level}, count={count}")

    sync_redis = _get_sync_redis(r)
    reporter = QuestionProgressReporter(sync_redis, job_id)
    reporter.start(topic, level, count)

    manager = get_model_manager()

    try:
        async with manager.gpu_lock:
            difficulty = DifficultyLevel(level)
            questions = await asyncio.to_thread(generate_questions, topic, difficulty, count)

        questions_data = [q.to_dict() for q in questions]
        reporter.complete(questions_data)
        logger.info(f"Question job {job_id} completed: {len(questions)} questions")

    except Exception as e:
        reporter.fail(str(e))
        logger.exception(f"Question job {job_id} failed: {e}")


# ============ Evaluation Queue Consumer ============


async def consume_evaluation_queue() -> None:
    """Consume evaluation jobs from Redis queue (background task)."""
    logger.info("Evaluation queue consumer started")

    while True:
        try:
            r = await get_redis()
            result = await r.brpop("evaluation:queue:pending", timeout=5)

            if not result:
                continue

            _, job_data_str = result
            try:
                job_data = json.loads(job_data_str)
            except json.JSONDecodeError:
                logger.error(f"Invalid evaluation job data: {job_data_str}")
                continue

            job_id = job_data.get("job_id")
            if not job_id:
                logger.error(f"Missing job_id in evaluation job: {job_data}")
                continue

            await _handle_evaluation_job(r, job_id, job_data)

        except aioredis.ConnectionError as e:
            logger.error(f"Redis connection error in evaluation consumer: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Evaluation queue consumer stopping")
            break
        except Exception as e:
            logger.exception(f"Unexpected error in evaluation consumer: {e}")
            await asyncio.sleep(1)


async def _handle_evaluation_job(r: aioredis.Redis, job_id: str, job_data: dict) -> None:
    """Handle a single evaluation job.

    Job data format from Spring:
    {
        "job_id": "eval-{answerId}-{uuid}",
        "answer_id": 123,
        "answer_type": "AUDIO" | "TEXT",
        "audio_url": "http://minio:9000/...",  (for AUDIO)
        "text_content": "...",                  (for TEXT)
        "question_text": "...",
        "question_type": "past_experience",
        "difficulty_level": "IH"
    }
    """
    from app.worker.evaluation_handler import handle_evaluation

    logger.info(f"Processing evaluation job {job_id}")
    result_key = f"evaluation:results:{job_id}"

    try:
        # Mark as processing
        await r.hset(f"evaluation:job:{job_id}", mapping={
            "status": "processing",
            "job_id": job_id,
        })

        evaluation_result = await handle_evaluation(job_data)

        # Store result in Redis hash
        await r.hset(result_key, mapping=evaluation_result)
        await r.expire(result_key, 3600)  # 1 hour TTL

        # Update job status
        await r.hset(f"evaluation:job:{job_id}", mapping={"status": "completed"})

        logger.info(f"Evaluation job {job_id} completed: grade={evaluation_result.get('predicted_grade')}")

    except Exception as e:
        error_msg = str(e)
        logger.exception(f"Evaluation job {job_id} failed: {error_msg}")

        await r.hset(result_key, mapping={
            "status": "failed",
            "error": error_msg,
        })
        await r.expire(result_key, 3600)

        await r.hset(f"evaluation:job:{job_id}", mapping={
            "status": "failed",
            "error": error_msg,
        })


# ============ Helpers ============

_sync_redis_client = None


def _get_sync_redis(async_redis: aioredis.Redis) -> "redis.Redis":
    """Get or create cached sync Redis client.

    ProgressReporter uses the sync redis.Redis API, so we need a sync client.
    """
    global _sync_redis_client
    if _sync_redis_client is None:
        import redis as sync_redis
        settings = get_settings()
        _sync_redis_client = sync_redis.from_url(settings.redis_url, decode_responses=True)
    return _sync_redis_client
