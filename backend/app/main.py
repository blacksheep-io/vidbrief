"""FastAPI application entry-point with lifespan, CORS, and health check."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.redis import close_redis

logger = logging.getLogger(__name__)


# ── Lifespan ─────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup / shutdown lifecycle hook."""

    # ── Startup ──────────────────────────────────────────────────────────
    logger.info("Starting %s (env=%s)", settings.APP_NAME, settings.APP_ENV)

    # Ensure storage directories exist
    for dir_path in (
        settings.STORAGE_DIR,
        settings.UPLOAD_DIR,
        settings.OUTPUT_DIR,
        settings.TEMP_DIR,
    ):
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        logger.info("Ensured directory: %s", dir_path)

    # Create database tables (dev convenience – use Alembic in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables verified / created.")

    yield  # ← application is running

    # ── Shutdown ─────────────────────────────────────────────────────────
    logger.info("Shutting down %s …", settings.APP_NAME)
    await engine.dispose()
    await close_redis()
    logger.info("Shutdown complete.")


# ── App factory ──────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    """Build and return the FastAPI application instance."""

    app = FastAPI(
        title=settings.APP_NAME,
        description="AI-powered video/audio-to-knowledge platform API",
        version="0.1.0",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(api_router)

    return app


app = create_app()


# ── Health check ─────────────────────────────────────────────────────────
@app.get("/api/health", tags=["health"])
async def health_check() -> dict:
    """Lightweight health probe."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
    }
