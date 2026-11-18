"""
VidBrief - Async Queue Worker
Consumes job IDs from the Redis queue and runs the processing pipeline.

Run from the backend directory:

    python -m app.workers.worker

The worker is a long-running process. It survives transient Redis
disconnects (retries with backoff) and processes one job at a time.
"""
from __future__ import annotations

import asyncio
import json
import logging
import signal
import uuid
from typing import Awaitable, Callable, Optional

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.redis import JOB_QUEUE_KEY, close_redis, redis_client
from app.workers.pipeline import process_job

logger = logging.getLogger(__name__)

JobProcessor = Callable[[uuid.UUID], Awaitable[None]]
REDIS_RETRY_DELAY_SECONDS = 5


async def run_worker(
    redis: aioredis.Redis,
    *,
    process: JobProcessor = process_job,
    poll_timeout: int = 5,
) -> None:
    """Blocking loop: pop job IDs from the queue and process them.

    ``redis`` and ``process`` are injectable so tests can run the loop
    against a stub queue without a real Redis server.
    """
    logger.info("Worker started; listening on queue %r", JOB_QUEUE_KEY)

    while True:
        try:
            item = await redis.brpop(JOB_QUEUE_KEY, timeout=poll_timeout)
        except (redis.exceptions.ConnectionError, OSError) as exc:
            logger.warning(
                "Redis connection lost (%s); retrying in %ds …",
                exc, REDIS_RETRY_DELAY_SECONDS,
            )
            await asyncio.sleep(REDIS_RETRY_DELAY_SECONDS)
            continue

        if item is None:
            continue  # poll timeout, nothing to do

        _, payload = item
        try:
            data = json.loads(payload)
            job_id = uuid.UUID(data["job_id"])
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            logger.error("Malformed queue payload %r: %s", payload, exc)
            continue

        logger.info("Dequeued job %s", job_id)
        try:
            await process(job_id)
        except Exception:  # noqa: BLE001
            # The pipeline already persists the failure on the job record.
            logger.exception("Job %s raised during processing", job_id)


async def _shutdown(sig: Optional[signal.Signals]) -> None:
    logger.info("Received %s; shutting down worker…", sig.name if sig else "signal")
    await close_redis()
    logger.info("Worker stopped.")


async def _main() -> None:
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(_shutdown(s)))
        except (NotImplementedError, RuntimeError):
            pass  # Windows / non-main-thread: rely on KeyboardInterrupt

    try:
        await run_worker(redis_client)
    except asyncio.CancelledError:
        await _shutdown(None)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s [%(name)s] %(message)s",
    )
    logger.info(
        "Starting VidBrief worker (queue=%r, redis=%s)",
        JOB_QUEUE_KEY, settings.REDIS_URL,
    )
    try:
        asyncio.run(_main())
    except KeyboardInterrupt:
        logger.info("Worker interrupted by user.")


if __name__ == "__main__":
    main()
