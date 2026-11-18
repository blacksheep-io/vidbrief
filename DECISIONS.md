# DECISIONS.md

Record of important architectural decisions. Reconsider only with new
evidence — do not relitigate settled choices.

## D1 — Custom Redis list queue instead of RQ/Celery

- **Decision:** Jobs are enqueued by `RPUSH`ing JSON `{"job_id": ...}` to the
  Redis list `vidbrief:job_queue`; a small async worker (`app/workers/worker.py`)
  `BRPOP`s and processes them.
- **Reason:** The baseline API already enqueued this way; an async-native
  custom loop avoids RQ's sync/process management and keeps the stack small.
  Job state lives in the DB, so the queue is only a trigger.
- **Alternatives considered:** RQ (already pinned in requirements but unused),
  Celery, FastAPI BackgroundTasks (no durability, no separate process).
- **Consequences:** `rq==2.1.0` is dead weight in `requirements.txt` (remove
  later). Worker must be run as a separate process.

## D2 — Database is the source of truth for job progress

- **Decision:** The pipeline commits status transitions per stage
  (`extracting → transcribing → processing → generating_pdf → completed`)
  so clients poll `GET /api/jobs/{id}` for progress.
- **Reason:** No WebSocket/push infra needed; polling is simple and robust.
- **Alternatives considered:** WebSockets/SSE, Redis pub/sub progress events.
- **Consequences:** Progress granularity is per-stage (no intra-stage
  percentages yet). The frontend should poll (~3 s) while active.

## D3 — Dependency injection in the pipeline for testability

- **Decision:** `process_job()` takes optional `session_factory`,
  `transcript_provider`, `llm_provider`, and `output_dir` parameters.
- **Reason:** Enables full pipeline tests with SQLite + fake providers — no
  Redis, Postgres, API keys, GPU, or network required.
- **Alternatives considered:** integration tests only (need Docker), mocks
  patched at module level (brittle).
- **Consequences:** Tests stay cheap and deterministic; keep these parameters
  stable.

## D4 — Portable schema: GUID primary key, VARCHAR enums, JSON columns

- **Decision:** `GUID` TypeDecorator (Postgres UUID ↔ SQLite CHAR(36)),
  `native_enum=False` enums, JSON for transcript segments/summary sections.
- **Reason:** One codebase works against Postgres (production/compose) and
  SQLite (local dev/tests) without conditional logic.
- **Alternatives considered:** Postgres-only types; separate dev schema.
- **Consequences:** Enum checks are app-enforced (SQLAlchemy validates);
  initial Alembic revision still pending.

## D5 — Extraction provider abstraction

- **Decision:** `ExtractionProvider` ABC (`extract`, `is_available`,
  `supports_source`) with `TranscriptResult`/`TranscriptSegment` as the
  normalized interchange format; YouTube (yt-dlp) and Whisper implement it.
- **Reason:** New sources (direct URL, DownSub API) can be added without
  touching the pipeline or AI engine.
- **Alternatives considered:** hardcoded YouTube/whisper branches in the
  worker.
- **Consequences:** `transcription/` intentionally imports the base classes
  from `extraction/base.py` (fixed from a broken import this session).

## D6 — Blocking work runs in worker threads

- **Decision:** Whisper transcription, ffmpeg audio extraction, LLM calls,
  and PDF rendering run via `asyncio.to_thread` inside the async pipeline.
- **Reason:** Keeps the event loop responsive in the API process and makes
  the worker share the same async code.
- **Alternatives considered:** sync worker, separate thread pools.
- **Consequences:** CPU-heavy work is sequential per job in the worker
  (fine for a single-user local tool).

## D7 — PDF fonts: optional TTF registration with Helvetica fallback

- **Decision:** `PDFGenerator` scans `PDF_FONT_DIR` for known TTFs (Noto Sans
  etc.), registers them, else falls back to built-in Helvetica.
- **Reason:** Zero new dependencies and portable across machines; users can
  drop TTFs in for Bengali/wide-script coverage.
- **Alternatives considered:** bundling fonts (bloats repo, license review),
  switching to WeasyPrint (heavy native deps).
- **Consequences:** Bengali PDF output renders correctly only when a Bengali
  TTF is placed in `PDF_FONT_DIR`; documented in README/HANDOFF.

## D8 — Frontend contract follows the backend

- **Decision:** The frontend TS types/api client must be rewritten to match
  the existing backend API exactly (raw JSON responses, `/uploads` +
  `/jobs` two-step upload, path-param downloads, backend enums).
- **Reason:** The backend is the complete, tested half; the scaffold's
  `lib/api.ts` and `types/index.ts` were written against an earlier design
  (envelope `{success,data}`, different enums/routes).
- **Alternatives considered:** changing the backend to match the scaffold
  (would churn tested code and break the documented API).
- **Consequences:** Next milestone starts with contract alignment (§15 of
  HANDOFF.md lists every mismatch).

## D9 — Bilingual (EN/BN) product identity

- **Decision:** UI copy and reading-depth/language options carry English +
  Bengali labels (`labelBn`, `nativeLabel` in `constants.ts`); AI output
  language options are `same/en/bn`.
- **Reason:** Target users include Bengali speakers; visible in the prepared
  constants and the AI engine's Bengali instruction branches.
- **Consequences:** New UI must preserve bilingual labels; adding languages
  means updating backend enum validation (`SourceLanguageEnum`,
  `OutputLanguageEnum`) and the engine's language instructions together.

## D10 — Sandbox-compatible build & test artifact placement

- **Decision:** Frontend build artifacts live outside `node_modules` and the
  pre-existing tree (`../dist` output, `.vite-cache`, `.tsbuildinfo/`), Vite
  runs with `--configLoader native` and a plain-ESM `vite.config.mjs`, and
  the test suite replaces pytest's `tmp_path` with a fixture built from a
  plain `os.mkdir` (no POSIX mode), with pytest's cache provider disabled.
- **Reason:** DSH-sandboxed shells deny child processes writes inside
  pre-existing subfolders and cannot traverse dirs created via
  `mkdir(mode=…)` (owner-only DACLs, used by `tempfile.mkdtemp` and pytest's
  TempPathFactory). These choices make `pytest` and `npm run build` work
  under the sandbox with zero functional cost elsewhere.
- **Alternatives considered:** run builds/tests only in full access (every
  session needs escalation); pin absolute machine paths (breaks portability).
- **Consequences:** `dist/` sits at the repo root (gitignored); test temp
  dirs may linger at the TMP root after runs on sandboxed machines (harmless,
  gitignored via `vidbrief-tmp-*/`).
