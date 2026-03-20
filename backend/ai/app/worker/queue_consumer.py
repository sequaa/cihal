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

            await _handle_indexing_job(r, job_id, youtube_url, job_data.get("channel_id_pk"))

        except aioredis.ConnectionError as e:
            logger.error(f"Redis connection error in indexing consumer: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Indexing queue consumer stopping")
            break
        except Exception as e:
            logger.exception(f"Unexpected error in indexing consumer: {e}")
            await asyncio.sleep(1)


async def _handle_indexing_job(r: aioredis.Redis, job_id: str, youtube_url: str, channel_id_pk: int | None = None) -> None:
    """Handle a single indexing job using LangGraph pipeline."""
    import asyncio
    from app.ingestion.graph import get_ingestion_graph, COMPLETED, PARTIAL, FAILED, SKIPPED
    from app.orchestrator import get_model_manager

    logger.info(f"Processing indexing job {job_id}: {youtube_url}")

    # Use sync Redis for progress reporter (it uses sync redis.Redis API)
    sync_redis = _get_sync_redis(r)
    reporter = ProgressReporter(sync_redis, job_id)
    reporter.start(youtube_url)

    manager = get_model_manager()
    final_state = None

    try:
        graph = get_ingestion_graph()

        # Build the initial state for the graph
        initial_state = {
            "video_url": youtube_url,
            "video_id": None,
            "video_title": None,
            "video_channel": None,
            "raw_transcript": None,
            "extracted_metadata": None,
            "validation_errors": [],
            "retry_count": 0,
            "raw_chunks_count": 0,
            "processed_chunks_count": 0,
            "final_status": "",
            "error_message": None,
            "video_category": None,
            "target_level": None,
            "topic_category": None,
            "question_type": None,
            "video_tags": [],
            "instructor": None,
        }

        async with manager.gpu_lock:
            final_state = await graph.ainvoke(initial_state)

        status = final_state.get("final_status", FAILED)

        if status == COMPLETED:
            reporter.complete(video_title=final_state.get("video_title"))
            logger.info(f"Indexing job {job_id} completed")
        elif status == PARTIAL:
            reporter.fail("LLM metadata extraction failed — raw content saved")
            logger.warning(f"Indexing job {job_id} partially completed (raw only)")
        elif status == SKIPPED:
            reporter.fail(final_state.get("error_message", "Skipped"))
            logger.warning(f"Indexing job {job_id} skipped: {final_state.get('error_message')}")
        else:
            reporter.fail(final_state.get("error_message", "Unknown error"))
            logger.error(f"Indexing job {job_id} failed: {final_state.get('error_message')}")

    except Exception as e:
        reporter.fail(str(e))
        logger.exception(f"Indexing job {job_id} failed with exception: {e}")
        error_to_save = e # Store exception for finally block
    finally:
        manager.unload_whisper()

        # Update RDB with results (Eventual Consistency mechanism)
        if final_state is not None:
            from app.db.video_db import update_video_metadata, update_channel_sync_time

            status = final_state.get("final_status", FAILED)

            # 1. Update individual Video Metadata
            try:
                await update_video_metadata(
                    video_id=job_id,
                    status=status,
                    title=final_state.get("video_title"),
                    video_category=final_state.get("video_category"),
                    topic_category=final_state.get("topic_category"),
                    target_level=final_state.get("target_level"),
                    question_type=final_state.get("question_type"),
                    tags=final_state.get("video_tags"),
                    instructor=final_state.get("instructor"),
                    error_message=final_state.get("error_message"),
                )

                # 2. Update Channel last_sync_time if completely successful
                if status == COMPLETED and channel_id_pk:
                    await update_channel_sync_time(channel_id_pk)

            except Exception as e:
                logger.error(f"Failed to update RDB metadata for {job_id}: {e}")
        else:
            # Case where final_state is None due to exception before/during ainvoke
            from app.db.video_db import update_video_metadata
            try:
                await update_video_metadata(
                    video_id=job_id,
                    status=FAILED,
                    error_message=f"Pipeline crashed abruptly: {str(error_to_save) if 'error_to_save' in locals() else 'Unknown exception'}"
                )
            except Exception as e:
                logger.error(f"Failed to mark crashed job {job_id} as FAILED: {e}")


# ============ Question Queue Consumer ============


async def consume_question_queue() -> None:
    """Consume question generation/extraction jobs from Redis queue (background task)."""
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
            job_type = job_data.get("job_type", "GENERATION") # Default to GEN for legacy

            if not job_id:
                logger.error(f"Missing job_id for question job: {job_data}")
                continue

            await _handle_question_job(r, job_id, job_type, job_data)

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
    r: aioredis.Redis, job_id: str, job_type: str, job_data: dict
) -> None:
    """Handle a single question job (Extraction or Generation)."""
    from app.orchestrator import get_model_manager
    from app.question.generator import extract_questions_from_video, generate_questions_crag
    from app.question.models import QuestionType
    from app.db.video_db import save_extracted_questions, save_generated_questions

    logger.info(f"Processing {job_type} job {job_id}")

    sync_redis = _get_sync_redis(r)
    reporter = QuestionProgressReporter(sync_redis, job_id)
    
    # Simple start notification
    reporter._publish_event("started", {"job_type": job_type})

    manager = get_model_manager()

    try:
        if job_type == "EXTRACTION":
            video_id = job_data.get("video_id")
            if not video_id:
                raise ValueError("video_id required for EXTRACTION job")
            
            async with manager.gpu_lock:
                questions = await extract_questions_from_video(video_id)
            
            # Save to DB
            await save_extracted_questions(questions, video_id)
            
            # Report completion
            questions_data = [{"text": q.question_text} for q in questions]
            reporter.complete(questions_data)
            
        else: # GENERATION
            topic = job_data.get("topic")
            q_type_str = job_data.get("question_type", "past_experience")
            count = job_data.get("count", 5)
            
            if not topic:
                raise ValueError("topic required for GENERATION job")
            
            q_type = QuestionType(q_type_str)
            
            async with manager.gpu_lock:
                questions = await generate_questions_crag(topic, q_type, count)
            
            # Save to DB
            await save_generated_questions(questions)
            
            # Report completion
            questions_data = [q.model_dump() for q in questions] # Pydantic v2 model_dump
            reporter.complete(questions_data)

        logger.info(f"{job_type} job {job_id} completed successfully")

    except Exception as e:
        reporter.fail(str(e))
        logger.exception(f"{job_type} job {job_id} failed: {e}")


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


# ============ Channel Scraping Queue Consumer ============

async def consume_channel_queue() -> None:
    """Consume channel scraping jobs from Redis queue (background task)."""
    logger.info("Channel scraping queue consumer started")

    while True:
        try:
            r = await get_redis()
            result = await r.brpop("channel_scraping:queue:pending", timeout=5)

            if not result:
                continue

            _, job_data_str = result
            try:
                job_data = json.loads(job_data_str)
            except json.JSONDecodeError:
                logger.error(f"Invalid channel job data: {job_data_str}")
                continue

            channel_id_pk = job_data.get("id")
            handle = job_data.get("handle")
            last_sync_time_str = job_data.get("lastSyncTime")

            if not channel_id_pk or not handle:
                logger.error(f"Missing id or handle in channel job: {job_data}")
                continue
                
            last_sync_time = None
            if last_sync_time_str:
                from datetime import datetime
                try:
                    # Parse standard ISO 8601 from Java
                    last_sync_time = datetime.fromisoformat(last_sync_time_str)
                except ValueError:
                    logger.warning(f"Could not parse lastSyncTime: {last_sync_time_str}")

            await _handle_channel_job(r, channel_id_pk, handle, last_sync_time)

        except aioredis.ConnectionError as e:
            logger.error(f"Redis connection error in channel consumer: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Channel queue consumer stopping")
            break
        except Exception as e:
            logger.exception(f"Unexpected error in channel consumer: {e}")
            await asyncio.sleep(1)


async def _handle_channel_job(
    r: aioredis.Redis, channel_id_pk: int, handle: str, last_sync_time
) -> None:
    """Handle scraping a single channel and dispatching new videos."""
    from app.youtube.channel_scraper import get_channel_video_ids
    from app.db.video_db import filter_existing_video_ids, create_pending_video
    
    logger.info(f"Processing channel job for {handle} (ID: {channel_id_pk})")
    
    try:
        # 1. Scrape video IDs using yt-dlp
        video_ids = await asyncio.to_thread(get_channel_video_ids, handle)
        if not video_ids:
            logger.info(f"No new videos found for channel {handle}")
            return
            
        # 2. Filter out already ingested videos via direct PostgreSQL check
        new_video_ids = await filter_existing_video_ids(video_ids)
        if not new_video_ids:
            logger.info(f"All {len(video_ids)} extracted videos for {handle} are already in DB.")
            return
            
        logger.info(f"Found {len(new_video_ids)} completely new videos for {handle}.")
        
        # 3. Create PENDING records and push to individual video indexing queue
        for vid in new_video_ids:
            # Create DB record FIRST to ensure tracking
            await create_pending_video(vid, channel_id_pk)
            
            # Format expected by consume_indexing_queue
            job_payload = {
                "job_id": vid, # Use videoId as jobId for direct tracking
                "youtube_url": f"https://www.youtube.com/watch?v={vid}",
                "channel_id_pk": channel_id_pk # Carry channel pk for eventual consistency
            }
            
            # Push to the existing pipeline queue
            await r.lpush("indexing:queue:pending", json.dumps(job_payload))
            logger.debug(f"Dispatched target video to indexing queue: {vid}")
            
    except Exception as e:
        logger.exception(f"Channel scraping job for {handle} failed: {e}")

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
