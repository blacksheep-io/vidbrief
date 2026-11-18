"""Top-level API router that aggregates all sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.jobs import router as jobs_router

api_router = APIRouter()

api_router.include_router(jobs_router, prefix="/api", tags=["jobs"])
