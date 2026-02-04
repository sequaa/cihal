"""Worker module for processing jobs from Redis queue."""

from app.worker.progress_reporter import ProgressReporter
from app.worker.question_worker import QuestionProgressReporter
from app.worker.unified_worker import UnifiedWorker

# Legacy workers (deprecated, use UnifiedWorker instead)
from app.worker.redis_worker import RedisWorker
from app.worker.question_worker import QuestionWorker

__all__ = [
    # Recommended
    "UnifiedWorker",
    "ProgressReporter",
    "QuestionProgressReporter",
    # Legacy (deprecated)
    "RedisWorker",
    "QuestionWorker",
]
