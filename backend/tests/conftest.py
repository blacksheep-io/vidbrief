"""Shared pytest fixtures for VidBrief backend tests.

Notes for sandboxed dev environments:
- The built-in ``tmp_path`` fixture (via pytest's TempPathFactory) creates
  directories with ``mkdir(mode=0o700)``. On Windows sandboxes this yields
  directories with a restrictive DACL that later processes cannot enter or
  delete. We therefore provide our own ``tmp_path`` built on plain
  ``tempfile.mkdtemp`` (no POSIX mode), honouring ``VIDBRIEF_TMP_ROOT`` /
  ``TMP`` / ``TEMP`` when set.
- Tests are run with ``-p no:cacheprovider`` (see pytest.ini ``addopts``) so
  pytest writes nothing outside the fixtures' own directories.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base
from app.models.job import Job  # noqa: F401 — register model with Base.metadata


@pytest.fixture
def tmp_path():
    """Sandbox-safe temporary directory.

    Built with a plain ``os.mkdir`` (no POSIX mode): on Windows sandboxes any
    mode-bearing mkdir (``tempfile.mkdtemp`` and pytest's TempPathFactory
    included) produces an owner-only DACL that later processes cannot write
    inside. Honours ``VIDBRIEF_TMP_ROOT`` / ``TMP`` / ``TEMP`` when set.
    """
    base = (
        os.environ.get("VIDBRIEF_TMP_ROOT")
        or os.environ.get("TMP")
        or os.environ.get("TEMP")
        or None
    )
    directory = os.path.join(base or "", f"vidbrief-tmp-{os.urandom(8).hex()}")
    os.mkdir(directory)
    try:
        yield Path(directory)
    finally:
        shutil.rmtree(directory, ignore_errors=True)


@pytest_asyncio.fixture
async def session_factory(tmp_path: Path):
    """Async session factory bound to a throwaway SQLite file database."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield factory

    await engine.dispose()
