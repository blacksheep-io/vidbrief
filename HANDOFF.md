# HANDOFF.md

> Read this file first. It is the authoritative snapshot for any AI coding
> agent continuing VidBrief development without access to prior conversations.
> The codebase is the source of truth; this file tells you where to look.

## 1. Project overview

VidBrief converts video/audio into structured knowledge documents. A user
provides a YouTube URL or uploads an audio/video file; the system extracts or
transcribes speech to text, runs hierarchical LLM summarization at three
reading depths (quick_brief / smart_notes / detailed_notes), and produces
downloadable PDF, TXT (transcript) and SRT (subtitles) files.

## 2. Project root directory

**`C:\VidBrief`** (Windows). All relative paths below are relative to it.

## 3. Current architecture

```
Frontend (React/Vite) ──HTTP──▶ FastAPI backend ──rpush──▶ Redis list "vidbrief:job_queue"
                                                               │  brpop (worker)
                 DB (Postgres/SQLite) ◀──updates── Worker: extract → transcribe
                 Files (storage/*)   ◀──writes─── → LLM summarize → PDF/TXT/SRT
```

- One API process (uvicorn) and one long-running worker process; they share
  the database and the Redis queue.
- Job statuses flow through DB rows, so the UI can poll `GET /api/jobs/{id}`.
- Storage paths come from settings (`UPLOAD_DIR`, `OUTPUT_DIR`, `TEMP_DIR`),
  never from hardcoded absolute paths.

## 4. Technology stack

- **Backend:** Python 3.12, FastAPI 0.115, SQLAlchemy 2.0 (async) + asyncpg
  (Postgres) or aiosqlite (SQLite dev), pydantic v2, Redis 5 (redis-py),
  faster-whisper 1.1 (ctranslate2), yt-dlp, openai SDK, tiktoken, reportlab,
  alembic (no migrations written yet), pytest + pytest-asyncio.
- **Frontend:** React 19, TypeScript, Vite 8, Tailwind CSS 4,
  @tanstack/react-query, axios, react-router-dom, framer-motion, lucide-react,
  react-dropzone, react-hot-toast, clsx. UI scaffold only — real UI not built.
- **Infra:** docker-compose (PostgreSQL 16 + Redis 7). Backend Dockerfile
  (python:3.12-slim + ffmpeg) exists but has no compose service entry yet.

## 5. Important folders and files

| Path | What it is |
|---|---|
| `backend/app/main.py` | FastAPI app factory + lifespan (creates dirs & tables) |
| `backend/app/core/config.py` | pydantic-settings `Settings` (all env vars) |
| `backend/app/core/database.py` | Async engine/session factory, `Base`, `get_db` |
| `backend/app/core/redis.py` | Redis pool + **`JOB_QUEUE_KEY = "vidbrief:job_queue"`** |
| `backend/app/api/jobs.py` | Entire jobs API (upload, CRUD, retry, transcript, document, download, delete) |
| `backend/app/models/job.py` | `Job` ORM model + enums (`SourceType`, `JobStatus`, `ReadingDepth`) + portable `GUID` type |
| `backend/app/schemas/job.py` | Pydantic schemas (`JobCreate`, `JobResponse`, …) |
| `backend/app/services/extraction/base.py` | `ExtractionProvider` ABC, `TranscriptResult`, `TranscriptSegment`, SRT/TXT helpers |
| `backend/app/services/extraction/youtube.py` | yt-dlp provider, `parse_srt`, `parse_vtt`, `extract_video_id` |
| `backend/app/services/transcription/whisper_provider.py` | faster-whisper provider (CPU/GPU; ffmpeg audio extraction) |
| `backend/app/services/ai/engine.py` | `AIEngine` (hierarchical chunked summarization), `LLMProvider`, `GeneratedDocument`, `DocumentSection` |
| `backend/app/services/pdf/generator.py` | `PDFGenerator` (reportlab; TTF fonts from `PDF_FONT_DIR`, Helvetica fallback) |
| `backend/app/workers/pipeline.py` | `process_job()` — one job end-to-end; DI-friendly |
| `backend/app/workers/worker.py` | `run_worker()` Redis loop + `main()` CLI (`python -m app.workers.worker`) |
| `backend/tests/` | `conftest.py` (SQLite + sandbox-safe `tmp_path` fixtures), `test_extraction.py`, `test_ai_engine.py`, `test_pdf.py`, `test_pipeline.py` |
| `backend/pytest.ini` | `asyncio_mode = auto`, `addopts = -p no:cacheprovider` |
| `backend/alembic.ini`, `backend/migrations/` | Alembic wired to async engine; **no revision files yet** |
| `frontend/vite.config.mjs` | Vite config (plain ESM: `@` alias, `cacheDir`/`outDir` at repo root, native config loader) |
| `frontend/src/lib/api.ts` | Axios client — **out of sync with backend contract** (see §15) |
| `frontend/src/lib/constants.ts` | Reading depths, languages, stages, file types (EN/BN labels) |
| `frontend/src/lib/utils.ts` | Duration/size/date formatting, YouTube URL helpers, debounce |
| `frontend/src/types/index.ts` | TS types — **out of sync** (see §15) |
| `frontend/src/App.tsx` | **Vite demo scaffold — the real UI lives nowhere yet** |
| `storage/{uploads,outputs,temp}/` | Runtime files (gitignored contents, `.gitkeep` only) |
| `.env.example` | All environment variable NAMES (dev placeholders) |
| `docker-compose.yml` | postgres + redis services |

## 6. Existing features and implementation status

**Working (verified by tests):**
- Upload endpoint with extension/MIME validation and 500 MB streaming limit.
- Job creation with validation (YouTube URL required for youtube source;
  file must exist for upload source) + enqueue to Redis.
- Job listing (pagination + status filter), detail, retry (failed→pending),
  delete (removes DB row + associated files).
- Transcript/document/download endpoints (404 until pipeline produces data).
- Processing pipeline: extraction (YouTube captions or whisper transcription),
  AI summarization (chunk → analyze → synthesize), PDF/TXT/SRT generation,
  per-stage DB commits, failure persistence.
- Worker loop with Redis reconnect backoff and malformed-payload tolerance.

**Present but unverified live:** whisper transcription (needs model download +
ffmpeg), YouTube extraction (needs network + captions availability), real LLM
calls (need API keys). All are exercised by tests only through fakes.

**Missing entirely:** frontend UI, auth, initial Alembic migration,
anthropic/google-genai provider packages.

## 7. API endpoints and current behavior

All under `/api` (see `backend/app/api/jobs.py`):

| Endpoint | Behavior |
|---|---|
| `GET /api/health` | `{status, app, env}` |
| `POST /api/uploads` | multipart `file` → `{file_path, original_filename, size_bytes}` (201) |
| `POST /api/jobs` | JSON `JobCreate` → creates+enqueues → `JobResponse` (201) |
| `GET /api/jobs?skip=&limit=&status=` | `{jobs: [JobResponse], total}` |
| `GET /api/jobs/{id}` | `JobResponse` (404 if missing) |
| `POST /api/jobs/{id}/retry` | failed→pending + re-enqueue (409 unless failed) |
| `GET /api/jobs/{id}/transcript` | `{job_id, title, detected_language, duration_seconds, transcript_text, transcript_segments}` (404 if no transcript) |
| `GET /api/jobs/{id}/document` | `{job_id, title, reading_depth, summary_text, summary_sections, key_takeaways, topics}` (404 if no summary) |
| `GET /api/jobs/{id}/download/{pdf\|txt\|srt}` | `FileResponse` with friendly filename (404 if file missing) |
| `DELETE /api/jobs/{id}` | 204; deletes row and all known files |

**Responses are raw JSON objects — there is NO `{success, data}` envelope.**
The frontend `api.ts` currently ASSUMES an envelope; this is the #1 contract
mismatch to fix (see §15).

**Queue payload:** `JSON {"job_id": "<uuid>", "enqueued_at": "<iso>"}`,
`RPUSH` to `vidbrief:job_queue`; worker `BRPOP`s with 5 s timeout.

## 8. Database schema and migrations

- Single table `jobs` (see `backend/app/models/job.py`). Portable `GUID`
  primary key (Postgres `UUID`, SQLite `CHAR(36)`).
- Columns: id, source_type (`youtube|upload`), source_url, original_filename,
  file_path, status (`pending|uploading|extracting|transcribing|processing|
  generating_pdf|completed|failed`), reading_depth (`quick_brief|
  smart_notes|detailed_notes`), source_language, output_language,
  include_timestamps, preserve_examples, extract_definitions,
  include_takeaways, title, duration_seconds, detected_language,
  transcript_text, transcript_segments (JSON), summary_text, summary_sections
  (JSON), key_takeaways (JSON), topics (JSON), pdf_path, txt_path, srt_path,
  error_message, processing_started_at, processing_completed_at, token_usage
  (JSON), created_at, updated_at.
- Enum columns use `native_enum=False` (VARCHAR + check) for SQLite/Postgres
  portability; values equal the enum names.
- **Migrations:** none. Dev uses `Base.metadata.create_all` in lifespan.
  `alembic` is configured (`migrations/env.py` reads `settings.DATABASE_URL`).
  Write an initial revision before any schema change in production.

## 9. Environment variables (NAMES only — never put secrets in this file)

`.env` is gitignored; `.env.example` is the template. Names:

```
APP_NAME, APP_ENV, DEBUG, SECRET_KEY, CORS_ORIGINS
DATABASE_URL, DATABASE_SYNC_URL (template only; unused by code)
REDIS_URL
STORAGE_DIR, UPLOAD_DIR, OUTPUT_DIR, TEMP_DIR, MAX_UPLOAD_SIZE_MB
LLM_PROVIDER, OPENAI_API_KEY, OPENAI_MODEL, GOOGLE_API_KEY, GOOGLE_MODEL
WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE
DOWNSUB_API_KEY, DOWNSUB_API_URL (unused by code)
PDF_FONT_DIR
MAX_TRANSCRIPT_LENGTH, MAX_PROCESSING_TIME_SECONDS, CHUNK_SIZE, CHUNK_OVERLAP
```

Note: `DATABASE_SYNC_URL` and `DOWNSUB_*` exist in the template but are not
consumed anywhere yet.

## 10. Commands to run the project

```powershell
# Infrastructure (needs Docker)
docker compose up -d

# Backend (from repo root; Python 3.12 via `py` launcher on Windows)
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env           # then fill keys
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Worker (second terminal)
Set-Location backend
..\.venv\Scripts\python.exe -m app.workers.worker

# Tests
Set-Location backend
..\.venv\Scripts\python.exe -m pytest

# Frontend (scaffold)
Set-Location frontend
npm install
npm.cmd run dev   # use npm.cmd on Windows (npm.ps1 blocked by execution policy)
npm.cmd run build # output goes to ../dist (repo root, gitignored)
```

**IMPORTANT for this specific dev machine (DSH sandbox):**
- The sandbox denies sandboxed processes (and their children) from writing
  inside pre-existing subfolders (`backend/`, `frontend/`, `node_modules/`)
  and denies dirs created with a POSIX mode (`mkdir(mode=…)`). Consequences:
  - `pytest`: run with `$env:TMP='C:\VidBrief'; $env:TEMP='C:\VidBrief'`
    — the suite's own `tmp_path` fixture uses plain `os.mkdir`.
  - `npm run build`: already sandbox-proofed (native config loader, cache +
    `dist` at repo root).
  - pip installs need full access / approval (pip's temp dirs) — one-time.
- PowerShell `Invoke-WebRequest`/`curl.exe` cannot reach pypi.org here;
  Python's urllib/pip can. Use Python for downloads.

## 11. Current Git branch and latest checkpoint

- Branch: `master`
- Repo was initialized this session; baseline commit:
  **`44245a9`** `chore: baseline snapshot of existing VidBrief scaffold`.
- Latest commit (pipeline milestone):
  **`4508a44`** `feat: complete backend processing pipeline + test suite + docs`;
  HEAD at time of writing **`712adc4`** (docs touch-up) — verify with
  `git log -1`.
- Never push unless the user explicitly asks.

## 12. Files modified during the latest session (pipeline milestone)

Created:
- `backend/app/services/pdf/generator.py`
- `backend/app/workers/pipeline.py`
- `backend/app/workers/worker.py`
- `backend/tests/{conftest.py, test_extraction.py, test_ai_engine.py, test_pdf.py, test_pipeline.py}`
- `backend/pytest.ini`
- `README.md`, `DEVELOPMENT_STATUS.md`, `HANDOFF.md`, `DECISIONS.md`
- `.gitattributes` (line-ending normalization)

Modified:
- `backend/app/services/transcription/whisper_provider.py` — fixed import
  (`from ..extraction.base import …`), moved blocking transcribe/ffmpeg calls
  into `asyncio.to_thread`
- `backend/app/services/ai/engine.py` — fixed `_parse_markdown_sections`:
  subsections at section boundaries were silently dropped (caught by tests)
- `backend/app/core/redis.py` — added `JOB_QUEUE_KEY`
- `backend/app/api/jobs.py` — `REDIS_JOB_QUEUE` now aliases `JOB_QUEUE_KEY`
- `backend/requirements.txt` — added `aiosqlite==0.20.0`, removed duplicate
  `httpx` line
- `docker-compose.yml` — postgres password aligned with `.env.example`
  (`vidbrief_pass`)
- `frontend/tsconfig.app.json` — added `@/*` → `./src/*` path alias (was
  missing: scaffold imports could not compile); removed TS7-unsupported
  `baseUrl`; moved tsBuildInfoFile out of `node_modules` (sandbox-friendly)
- `frontend/tsconfig.node.json` — tsBuildInfoFile moved likewise; now
  includes `vite.config.mjs` with `allowJs`
- `frontend/vite.config.ts` → **replaced by `frontend/vite.config.mjs`**
  (plain ESM so Vite loads it without bundling): `@` alias, `cacheDir`
  `../.vite-cache`, `build.outDir` `../dist` + `emptyOutDir: true`
- `frontend/package.json` — dev/build/preview scripts use
  `--configLoader native`
- `frontend/.gitignore`, `.gitignore` — ignore `.tsbuildinfo/`,
  `.vite-cache/`, `dist/`, `.pytest_cache/`, `.pytest-tmp/`,
  `vidbrief-tmp-*/`, `node-compile-cache/`
- `.env` (gitignored) — created from `.env.example` with dev defaults

Environment notes for THIS dev machine (DSH sandbox):
- Sandboxed processes cannot write inside pre-existing subfolders
  (`backend/`, `frontend/`, `node_modules/`) and cannot use dirs created
  with a POSIX mode (`mkdir(mode=…)` — includes `tempfile.mkdtemp` and
  pytest's TempPathFactory). The test suite and Vite config are
  sandbox-proofed (plain `os.mkdir` fixtures; root-level build dirs).
  With a full-access file policy none of this applies.
- The workspace root ACL was repaired this session (user FullControl made
  inheritable; snapshot was removed after verification).
- PowerShell `Invoke-WebRequest`/`curl.exe` could not reach pypi.org here
  while Python's urllib/pip could — use Python for downloads.
- `npm.ps1` is blocked by execution policy — call `npm.cmd`.

## 13. Tests performed and their results

Command: `cd backend && ..\.venv\Scripts\python.exe -m pytest`

Suite (no external services needed — SQLite file DB + fake providers):
- `test_extraction.py` — SRT/VTT parsing, YouTube URL ID extraction,
  deduplication, SRT/TXT serialization.
- `test_ai_engine.py` — normalization, chunking, depth instructions, JSON
  parse + fallback, end-to-end process with fake LLM, Bengali instructions,
  markdown section parsing.
- `test_pdf.py` — PDF generation (magic bytes, size, escaping, minimal doc).
- `test_pipeline.py` — full upload job → completed with all DB fields and
  output files; YouTube source routing; failure → `failed` + error message;
  skip non-pending; missing job raises.

Latest run result (2026-11-18): **27/27 passed in 0.68 s**; frontend
`npm run build` exits 0. On the sandboxed machine the test command was
`$env:TMP='C:\VidBrief'; $env:TEMP='C:\VidBrief'; ..\.venv\Scripts\python.exe -m pytest -q`
(plain temp roots only matter under the sandbox).

## 14. Known errors and limitations

- No Docker/ffmpeg/Redis/LLM keys on the last dev machine → no live
  end-to-end run yet. Tests prove the logic; a real run requires those.
- Whisper model weights download on first use (~150 MB for `base`).
- faster-whisper VAD requires onnxruntime (installed with requirements).
- Video transcription needs `ffmpeg` on PATH (included in backend Dockerfile).
- YouTube extraction requires the video to have captions; otherwise jobs fail
  with a clear error suggesting upload transcription.
- `LLM_PROVIDER=google` raises `ImportError` because `google-genai` is not
  installed (see §16 for the one-line fix).
- `LLM_PROVIDER=anthropic` is not implemented in `engine.py` at all.

## 15. Current incomplete task — frontend contract alignment + UI (NEXT)

The frontend scaffold is from a **different design iteration than the
backend**. Concrete mismatches to fix in `frontend/src/`:

| Frontend expects | Backend actually does |
|---|---|
| `ApiResponse<T>` = `{success, data}` envelope | raw objects (`JobResponse` has no envelope) |
| `POST /jobs/upload` multipart (file + options) | `POST /api/uploads` (file only) then `POST /api/jobs` (JSON) |
| `GET /jobs/{id}/download?format=pdf` | `GET /jobs/{id}/download/{fmt}` path param; formats `pdf\|txt\|srt` (no md/docx) |
| statuses `downloading/generating` | `extracting/transcribing/processing/generating_pdf` |
| readingDepth `brief/standard/detailed/comprehensive` | `quick_brief/smart_notes/detailed_notes` |
| camelCase fields | snake_case fields |
| `SourceType` includes `url` | only `youtube` and `upload` |
| 12 languages | `auto/en/bn` for source, `same/en/bn` for output |

## 16. Exact next steps for the incoming agent

1. **Read** `DEVELOPMENT_STATUS.md` and this file; run `git status` to confirm
   a clean tree, then `git log --oneline` to find the latest checkpoint.
2. **Align the frontend contract:** rewrite `frontend/src/types/index.ts` and
   `frontend/src/lib/api.ts` to match the real backend API (tables in §15 and
   endpoint list in §7). Keep the utility helpers in `utils.ts`/`constants.ts`
   (they are good), updating enums/labels where needed.
3. **Build the VidBrief UI** replacing the Vite demo in `App.tsx`:
   - Home: source selection (YouTube URL vs file upload via react-dropzone),
     reading depth cards (bilingual EN/BN labels from `constants.ts`),
     language and options toggles.
   - Progress: poll `GET /api/jobs/{id}` every ~3 s while status is active;
     show the stage pipeline.
   - Results: transcript view, generated document view, download buttons
     (pdf/txt/srt), retry on failure, job history from `GET /api/jobs`.
   - Use the existing Tailwind 4 setup, framer-motion, lucide-react,
     react-hot-toast — do not introduce new UI dependencies. Preserve the
     bilingual EN/BN identity and the dark, knowledge-tool aesthetic implied
     by the existing constants (no generic dashboard template).
4. `npm run build` must pass; keep `vite.config.ts` proxy if you add one
   (`/api` → `http://localhost:8000`) — none exists yet.
5. Optional quick wins afterwards: add `google-genai` to requirements for the
   Google provider; write the initial Alembic revision
   (`alembic revision --autogenerate`); remove unused `rq`/`tiktoken` if
   confirmed unused.
6. Update `DEVELOPMENT_STATUS.md`, `HANDOFF.md` (§11–13), and `DECISIONS.md`
   if the contract alignment changes any settled decision; create a local
   checkpoint commit.

## 17. Important design and architectural decisions

- **Custom Redis list queue, not RQ/Celery:** the API `RPUSH`es JSON payloads
  to `vidbrief:job_queue`; a small async worker `BRPOP`s them. Rationale:
  zero extra moving parts, async-native, already the design in the baseline.
- **Status-as-database-truth:** each pipeline stage commits the job status to
  the DB so polling clients see progress without a push channel.
- **Dependency injection in the pipeline:** `process_job()` accepts
  `session_factory`, `transcript_provider`, `llm_provider`, `output_dir` so
  the entire flow is testable without Redis/Postgres/API keys.
- **Portable GUID + native_enum=False:** schema works on Postgres and SQLite.
- **Provider abstraction for extraction:** `ExtractionProvider` ABC with
  `extract/is_available/supports_source`; whisper and YouTube implement it.
- **CPU-bound work in threads:** blocking transcribe/ffmpeg/LLM/PDF calls run
  via `asyncio.to_thread` so the event loop never blocks.
- **Environment-driven everything:** no absolute paths, no secrets in code;
  storage defaults under `./storage`.
- See `DECISIONS.md` for the full record.

## 18. Things the next agent must NOT change without good reason

- The queue key/format (`vidbrief:job_queue`, JSON `{"job_id": ...}`) — the
  API and worker share it.
- API routes and response shapes — frontend work must adapt TO the backend,
  not the other way (the backend is the more complete half).
- The `Job` model column names/enums — schema changes require a migration
  and a documented reason.
- Reading-depth enum values (`quick_brief/smart_notes/detailed_notes`) — the
  AI engine prompts are tuned to them.
- The provider abstraction (`extraction/base.py`) and `TranscriptResult`
  shape — whisper/youtube/pipeline/tests all depend on it.
- The DI parameters of `process_job()` — tests rely on them.
- `storage/` layout and `.gitignore` rules (keep uploads/outputs/temp
  contents out of git).
- The Vite scaffold's existing dependencies in `frontend/package.json`
  (they were chosen deliberately); add new UI deps only with justification.
