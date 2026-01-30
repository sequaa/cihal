"""Redis-based worker for processing indexing jobs."""

import json
import logging
import signal
import sys
from typing import Any

import redis

from app.config import get_settings
from app.ingestion.pipeline import ingest_video, IngestionStatus
from app.worker.progress_reporter import ProgressReporter

logger = logging.getLogger(__name__)


class RedisWorker:
    """Worker that processes indexing jobs from Redis queue."""

    QUEUE_KEY = "indexing:queue:pending"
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

        logger.info("Worker started, waiting for jobs...")

        while self.running:
            try:
                self._process_next_job()
            except redis.ConnectionError as e:
                logger.error(f"Redis connection error: {e}")
                self._reconnect()
            except Exception as e:
                logger.exception(f"Unexpected error: {e}")

        self.disconnect()
        logger.info("Worker stopped")

    def stop(self) -> None:
        """Stop the worker gracefully."""
        logger.info("Stopping worker...")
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
        youtube_url = job_data.get("youtube_url")

        if not job_id or not youtube_url:
            logger.error(f"Missing job_id or youtube_url: {job_data}")
            return

        self._process_job(job_id, youtube_url)

    def _process_job(self, job_id: str, youtube_url: str) -> None:
        """Process a single indexing job."""
        logger.info(f"Processing job {job_id}: {youtube_url}")

        reporter = ProgressReporter(self.redis, job_id)
        reporter.start(youtube_url)

        try:
            result = ingest_video(
                url_or_id=youtube_url,
                process_content_flag=True,
                progress_callback=reporter.update_progress,
            )

            if result.status == IngestionStatus.COMPLETED:
                reporter.complete(video_title=result.title)
                logger.info(f"Job {job_id} completed successfully")
            else:
                reporter.fail(result.error or "Unknown error")
                logger.error(f"Job {job_id} failed: {result.error}")

        except Exception as e:
            error_msg = str(e)
            reporter.fail(error_msg)
            logger.exception(f"Job {job_id} failed with exception: {error_msg}")


def run_worker() -> None:
    """Run the worker process."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = RedisWorker()
    worker.start()


if __name__ == "__main__":
    run_worker()
