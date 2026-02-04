"""Unified Redis worker for processing both indexing and question generation jobs."""

import json
import logging
import signal
from typing import Any

import redis

from app.config import get_settings
from app.ingestion.pipeline import ingest_video, IngestionStatus
from app.orchestrator import get_model_manager
from app.question.generator import generate_questions
from app.question.models import DifficultyLevel
from app.worker.progress_reporter import ProgressReporter
from app.worker.question_worker import QuestionProgressReporter

logger = logging.getLogger(__name__)


class UnifiedWorker:
    """
    Unified worker that processes both indexing and question generation jobs.

    Uses a single process to ensure GPU lock is shared between job types,
    preventing concurrent GPU usage and OOM errors.
    """

    INDEXING_QUEUE = "indexing:queue:pending"
    QUESTION_QUEUE = "question:queue:pending"
    BLOCK_TIMEOUT = 5  # seconds

    def __init__(self, redis_url: str | None = None):
        settings = get_settings()
        self.redis_url = redis_url or settings.redis_url
        self.redis: redis.Redis | None = None
        self.running = False

    def connect(self) -> None:
        """Connect to Redis."""
        self.redis = redis.from_url(self.redis_url, decode_responses=True)
        self.redis.ping()
        logger.info(f"Connected to Redis at {self.redis_url}")

    def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self.redis:
            self.redis.close()
            self.redis = None
            logger.info("Disconnected from Redis")

    def start(self) -> None:
        """Start the worker loop."""
        self.running = True
        self._setup_signal_handlers()
        self.connect()

        logger.info("Unified worker started, listening to queues: "
                    f"[{self.INDEXING_QUEUE}, {self.QUESTION_QUEUE}]")

        while self.running:
            try:
                self._process_next_job()
            except redis.ConnectionError as e:
                logger.error(f"Redis connection error: {e}")
                self._reconnect()
            except Exception as e:
                logger.exception(f"Unexpected error: {e}")

        self.disconnect()
        logger.info("Unified worker stopped")

    def stop(self) -> None:
        """Stop the worker gracefully."""
        logger.info("Stopping unified worker...")
        self.running = False

    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum: int, frame: Any) -> None:
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}")
        self.stop()

    def _reconnect(self) -> None:
        """Attempt to reconnect to Redis."""
        import time

        self.disconnect()
        for attempt in range(5):
            try:
                logger.info(f"Reconnection attempt {attempt + 1}/5...")
                time.sleep(2**attempt)
                self.connect()
                return
            except redis.ConnectionError:
                continue
        logger.error("Failed to reconnect to Redis")
        self.stop()

    def _process_next_job(self) -> None:
        """Process the next job from either queue."""
        if not self.redis:
            return

        # Listen to both queues, process whichever has a job first
        result = self.redis.brpop(
            [self.INDEXING_QUEUE, self.QUESTION_QUEUE],
            timeout=self.BLOCK_TIMEOUT
        )

        if not result:
            return

        queue_name, job_data_str = result

        try:
            job_data = json.loads(job_data_str)
        except json.JSONDecodeError:
            logger.error(f"Invalid job data from {queue_name}: {job_data_str}")
            return

        # Route to appropriate handler based on queue
        if self.INDEXING_QUEUE in queue_name:
            self._handle_indexing_job(job_data)
        elif self.QUESTION_QUEUE in queue_name:
            self._handle_question_job(job_data)
        else:
            logger.warning(f"Unknown queue: {queue_name}")

    def _handle_indexing_job(self, job_data: dict) -> None:
        """Handle an indexing job."""
        job_id = job_data.get("job_id")
        youtube_url = job_data.get("youtube_url")

        if not job_id or not youtube_url:
            logger.error(f"Missing job_id or youtube_url: {job_data}")
            return

        logger.info(f"Processing indexing job {job_id}: {youtube_url}")

        reporter = ProgressReporter(self.redis, job_id)
        reporter.start(youtube_url)

        manager = get_model_manager()

        try:
            result = ingest_video(
                url_or_id=youtube_url,
                process_content_flag=True,
                progress_callback=reporter.update_progress,
            )

            if result.status == IngestionStatus.COMPLETED:
                reporter.complete(video_title=result.title)
                logger.info(f"Indexing job {job_id} completed successfully")
            else:
                reporter.fail(result.error or "Unknown error")
                logger.error(f"Indexing job {job_id} failed: {result.error}")

        except Exception as e:
            error_msg = str(e)
            reporter.fail(error_msg)
            logger.exception(f"Indexing job {job_id} failed with exception: {error_msg}")
        finally:
            # Clear whisper cache after STT
            manager.unload_whisper()

    def _handle_question_job(self, job_data: dict) -> None:
        """Handle a question generation job."""
        job_id = job_data.get("job_id")
        topic = job_data.get("topic")
        level = job_data.get("level")
        count = job_data.get("count", 5)

        if not all([job_id, topic, level]):
            logger.error(f"Missing required fields for question job: {job_data}")
            return

        logger.info(f"Processing question job {job_id}: topic={topic}, level={level}, count={count}")

        reporter = QuestionProgressReporter(self.redis, job_id)
        reporter.start(topic, level, count)

        try:
            difficulty = DifficultyLevel(level)
            questions = generate_questions(topic, difficulty, count)

            # Convert to dict for storage
            questions_data = [q.to_dict() for q in questions]

            reporter.complete(questions_data)
            logger.info(f"Question job {job_id} completed: generated {len(questions)} questions")

        except Exception as e:
            error_msg = str(e)
            reporter.fail(error_msg)
            logger.exception(f"Question job {job_id} failed: {error_msg}")


def run_unified_worker() -> None:
    """Run the unified worker process."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = UnifiedWorker()
    worker.start()


if __name__ == "__main__":
    run_unified_worker()
