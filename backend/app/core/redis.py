"""Redis connection pool and FastAPI dependency."""

from __future__ import annotations

from typing import AsyncGenerator

import redis.asyncio as aioredis

from app.core.config import settings

# ── Queue key ─────────────────────────────────────────────────────────────
# Shared between the API (producer, app.api.jobs) and the worker (consumer,
# app.workers.worker). Payload is JSON: {"job_id": "...", "enqueued_at": "..."}
JOB_QUEUE_KEY = "vidbrief:job_queue"

# ── Connection pool ──────────────────────────────────────────────────────
redis_pool = aioredis.ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    max_connections=20,
)

redis_client = aioredis.Redis(connection_pool=redis_pool)


# ── Dependency ───────────────────────────────────────────────────────────
async def get_redis() -> AsyncGenerator[aioredis.Redis, None]:
    """FastAPI dependency that yields a Redis client backed by the shared pool."""
    client = aioredis.Redis(connection_pool=redis_pool)
    try:
        yield client
    finally:
        await client.aclose()


# ── Lifecycle helpers ────────────────────────────────────────────────────
async def close_redis() -> None:
    """Drain the connection pool — call on application shutdown."""
    await redis_client.aclose()
    await redis_pool.disconnect()
