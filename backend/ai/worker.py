#!/usr/bin/env python
"""Entry point for the indexing worker."""

from app.worker.redis_worker import run_worker

if __name__ == "__main__":
    run_worker()
