"""Redis-based worker for processing question generation jobs."""

import json
import logging
import signal
import sys
from datetime import datetime
from typing import Any

import redis

from app.config import get_settings
from app.orchestrator import get_model_manager
from app.question.generator import generate_questions
from app.question.models import DifficultyLevel

logger = logging.getLogger(__name__)


class QuestionProgressReporter:
    """Reports question generation job progress to Redis."""

    JOB_HASH_PREFIX = "question:job:"
    RUNNING_SET_KEY = "question:running"
    EVENTS_CHANNEL = "question:events"
    RESULTS_KEY_PREFIX = "question:results:"

    def __init__(self, redis_client: redis.Redis, job_id: str):
        self.redis = redis_client
        self.job_id = job_id
        self.job_key = f"{self.JOB_HASH_PREFIX}{job_id}"

    def start(self, topic: str, level: str, count: int) -> None:
        """Mark job as started."""
        self.redis.hset(
            self.job_key,
            mapping={
                "job_id": self.job_id,
                "topic": topic,
                "level": level,
                "count": str(count),
                "status": "running",
                "progress": "0",
                "started_at": datetime.utcnow().isoformat(),
            },
        )
        self.redis.sadd(self.RUNNING_SET_KEY, self.job_id)
        self._publish_event("started", {"topic": topic, "level": level, "count": count})

    def update_progress(self, progress: int, generated: int) -> None:
        """Update job progress."""
        self.redis.hset(
            self.job_key,
            mapping={
                "progress": str(progress),
                "generated": str(generated),
            },
        )
        self._publish_event("progress", {"progress": progress, "generated": generated})

    def complete(self, questions: list[dict]) -> None:
        """Mark job as completed and store results."""
        results_key = f"{self.RESULTS_KEY_PREFIX}{self.job_id}"
        self.redis.set(results_key, json.dumps(questions), ex=3600)  # 1 hour TTL

        self.redis.hset(
            self.job_key,
            mapping={
                "status": "completed",
                "progress": "100",
                "generated": str(len(questions)),
                "completed_at": datetime.utcnow().isoformat(),
            },
        )
        self.redis.srem(self.RUNNING_SET_KEY, self.job_id)
        self._publish_event("completed", {"count": len(questions)})

    def fail(self, error_message: str) -> None:
        """Mark job as failed."""
        self.redis.hset(
            self.job_key,
            mapping={
                "status": "failed",
                "error_message": error_message,
                "completed_at": datetime.utcnow().isoformat(),
            },
        )
        self.redis.srem(self.RUNNING_SET_KEY, self.job_id)
        self._publish_event("failed", {"error_message": error_message})

    def _publish_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Publish event to Redis Pub/Sub."""
        event = {
            "job_id": self.job_id,
            "event": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.redis.publish(self.EVENTS_CHANNEL, json.dumps(event))
        logger.debug(f"Published event: {event_type} for job {self.job_id}")


class QuestionWorker:
    """Worker that processes question generation jobs from Redis queue."""

    QUEUE_KEY = "question:queue:pending"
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

        logger.info("Question worker started, waiting for jobs...")

        while self.running:
            try:
                self._process_next_job()
            except redis.ConnectionError as e:
                logger.error(f"Redis connection error: {e}")
                self._reconnect()
            except Exception as e:
                logger.exception(f"Unexpected error: {e}")

        self.disconnect()
        logger.info("Question worker stopped")

    def stop(self) -> None:
        """Stop the worker gracefully."""
        logger.info("Stopping question worker...")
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
        """Process the next job from the queue."""
        if not self.redis:
            return

        result = self.redis.brpop(self.QUEUE_KEY, timeout=self.BLOCK_TIMEOUT)
        if not result:
            return

        _, job_data_str = result
        try:
            job_data = json.loads(job_data_str)
        except json.JSONDecodeError:
            logger.error(f"Invalid job data: {job_data_str}")
            return

        job_id = job_data.get("job_id")
        topic = job_data.get("topic")
        level = job_data.get("level")
        count = job_data.get("count", 5)

        if not all([job_id, topic, level]):
            logger.error(f"Missing required fields: {job_data}")
            return

        self._process_job(job_id, topic, level, count)

    def _process_job(self, job_id: str, topic: str, level: str, count: int) -> None:
        """Process a single question generation job."""
        logger.info(f"Processing job {job_id}: topic={topic}, level={level}, count={count}")

        reporter = QuestionProgressReporter(self.redis, job_id)
        reporter.start(topic, level, count)

        try:
            # Get model manager for GPU lock
            manager = get_model_manager()

            # Generate questions with GPU lock
            with manager.gpu_lock:
                difficulty = DifficultyLevel(level)
                questions = generate_questions(topic, difficulty, count)

            # Convert to dict for storage
            questions_data = [q.to_dict() for q in questions]

            # Store results and mark complete
            self._save_to_database(questions_data)
            reporter.complete(questions_data)

            logger.info(f"Job {job_id} completed: generated {len(questions)} questions")

        except Exception as e:
            error_msg = str(e)
            reporter.fail(error_msg)
            logger.exception(f"Job {job_id} failed: {error_msg}")

    def _save_to_database(self, questions: list[dict]) -> None:
        """Save generated questions to database via API callback."""
        # Questions are stored in Redis results key
        # Spring Boot will poll/callback to fetch and save to PostgreSQL
        # Alternatively, could use direct DB connection here
        pass


def run_question_worker() -> None:
    """Run the question worker process."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = QuestionWorker()
    worker.start()


if __name__ == "__main__":
    run_question_worker()
