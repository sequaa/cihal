"""Progress reporter for updating job status in Redis."""

import json
import logging
from datetime import datetime
from typing import Any

import redis

logger = logging.getLogger(__name__)


class ProgressReporter:
    """Reports job progress to Redis Hash and publishes events via Pub/Sub."""

    JOB_HASH_PREFIX = "indexing:job:"
    RUNNING_SET_KEY = "indexing:running"
    EVENTS_CHANNEL = "indexing:events"

    def __init__(self, redis_client: redis.Redis, job_id: str):
        self.redis = redis_client
        self.job_id = job_id
        self.job_key = f"{self.JOB_HASH_PREFIX}{job_id}"

    def start(self, youtube_url: str) -> None:
        """Mark job as started."""
        self.redis.hset(
            self.job_key,
            mapping={
                "job_id": self.job_id,
                "youtube_url": youtube_url,
                "status": "running",
                "progress": "0",
                "current_step": "starting",
                "started_at": datetime.utcnow().isoformat(),
            },
        )
        self.redis.sadd(self.RUNNING_SET_KEY, self.job_id)
        self._publish_event("started", {"youtube_url": youtube_url})

    def update_progress(self, progress: int, current_step: str) -> None:
        """Update job progress."""
        self.redis.hset(
            self.job_key,
            mapping={
                "progress": str(progress),
                "current_step": current_step,
            },
        )
        self._publish_event("progress", {"progress": progress, "current_step": current_step})

    def complete(self, video_title: str | None = None) -> None:
        """Mark job as completed."""
        mapping: dict[str, Any] = {
            "status": "completed",
            "progress": "100",
            "current_step": "completed",
            "completed_at": datetime.utcnow().isoformat(),
        }
        if video_title:
            mapping["video_title"] = video_title

        self.redis.hset(self.job_key, mapping=mapping)
        self.redis.srem(self.RUNNING_SET_KEY, self.job_id)
        self._publish_event("completed", {"video_title": video_title})

    def fail(self, error_message: str) -> None:
        """Mark job as failed."""
        self.redis.hset(
            self.job_key,
            mapping={
                "status": "failed",
                "current_step": "failed",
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
