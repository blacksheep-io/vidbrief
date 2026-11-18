# VidBrief

AI-powered video & audio → knowledge platform. Paste a YouTube link or upload an
audio/video file; VidBrief extracts the transcript, transcribes it, summarizes
it with an LLM at three reading depths, and produces downloadable
PDF / TXT / SRT outputs.

> **Status:** Backend pipeline is functional (API + queue worker + AI engine +
> PDF generation). The frontend UI is still under construction — see
> [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) and [HANDOFF.md](HANDOFF.md).

## Architecture

```
┌─────────────┐   REST/JSON    ┌──────────────────────┐   enqueue   ┌───────┐
│  Frontend   │ ─────────────▶ │  FastAPI backend      │ ──────────▶ │ Redis │
│ React/Vite  │                │  (async SQLAlchemy)   │             │ queue │
└─────────────┘                └──────────────────────┘             └───┬───┘
                                                                        │ brpop
                                                        ┌───────────────▼───────────────┐
                                                        │  Worker (python -m           │
                                                        │  app.workers.worker)          │
                                                        │  extract → transcribe → LLM   │
                                                        │  → PDF/TXT/SRT → DB update    │
                                                        └───────────────────────────────┘
```

- **Backend:** Python 3.12, FastAPI (async), SQLAlchemy 2.0 (async), PostgreSQL
  (or SQLite for local dev), Redis queue, faster-whisper (CPU/GPU), yt-dlp,
  reportlab, configurable LLM providers (OpenAI / Google).
- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS 4 (UI not built yet).
- **Infra:** Docker Compose for PostgreSQL 16 + Redis 7.

## Project layout

| Path | Purpose |
|---|---|
| `backend/app/main.py` | FastAPI entry point (lifespan, CORS, health) |
| `backend/app/api/jobs.py` | All job endpoints (upload, CRUD, transcript, document, download) |
| `backend/app/models/job.py` | SQLAlchemy `Job` model |
| `backend/app/schemas/job.py` | Pydantic request/response schemas |
| `backend/app/services/extraction/` | Transcript extraction (YouTube via yt-dlp) + provider base |
| `backend/app/services/transcription/` | Local transcription via faster-whisper |
| `backend/app/services/ai/engine.py` | Hierarchical LLM summarization engine |
| `backend/app/services/pdf/generator.py` | reportlab PDF renderer |
| `backend/app/workers/pipeline.py` | Per-job processing pipeline |
| `backend/app/workers/worker.py` | Redis queue consumer (long-running process) |
| `backend/tests/` | pytest suite (no external services required) |
| `frontend/src/` | React app (scaffold + prepared `lib/`, `types/`) |
| `storage/` | Runtime uploads / outputs / temp (gitignored contents) |

## Getting started

### 1. Infrastructure (PostgreSQL + Redis)

```bash
docker compose up -d
```

> On machines without Docker you can develop against SQLite by setting
> `DATABASE_URL=sqlite+aiosqlite:///./vidbrief.db` in `.env` (the API's job
> enqueue step still requires Redis).

### 2. Backend

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env          # then fill in your API keys
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Worker (required for jobs to process)

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m app.workers.worker
```

### 4. Frontend (scaffold only for now)

```powershell
Set-Location frontend
npm install
npm run dev          # vite dev server (native config loader)
npm run build        # production build → ../dist (repo root, gitignored)
```

## Testing

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest
```

The test suite uses a throwaway SQLite database and fake LLM/extraction
providers — no Redis, Docker, API keys, or GPU needed. It runs
out-of-the-box on normal machines; on sandboxed Windows shells that restrict
child-process writes, first set `$env:TMP='C:\VidBrief'` and
`$env:TEMP='C:\VidBrief'` (the fixtures then build their temp trees from
plain `os.mkdir`, which the sandbox permits).

## Environment variables

All configuration is environment-driven. See [.env.example](.env.example) for
the full list (never commit real secrets). Key variables:

- `DATABASE_URL`, `REDIS_URL`
- `LLM_PROVIDER` (`openai` | `google`) + corresponding API key and model
- `WHISPER_MODEL_SIZE` (`tiny`/`base`/`small`/`medium`/`large-v3`),
  `WHISPER_DEVICE` (`cpu`/`cuda`), `WHISPER_COMPUTE_TYPE` (`int8`/`float16`)
- `STORAGE_DIR`, `UPLOAD_DIR`, `OUTPUT_DIR`, `TEMP_DIR`, `MAX_UPLOAD_SIZE_MB`
- `CHUNK_SIZE`, `CHUNK_OVERLAP`, `MAX_TRANSCRIPT_LENGTH`

## API summary

| Method & path | Description |
|---|---|
| `POST /api/uploads` | Upload audio/video file (multipart) → server path |
| `POST /api/jobs` | Create job (youtube URL or uploaded file path) → enqueued |
| `GET /api/jobs` | List jobs (pagination, status filter) |
| `GET /api/jobs/{id}` | Job details incl. status |
| `POST /api/jobs/{id}/retry` | Re-enqueue a failed job |
| `GET /api/jobs/{id}/transcript` | Transcript text + segments |
| `GET /api/jobs/{id}/document` | Generated summary document |
| `GET /api/jobs/{id}/download/{pdf\|txt\|srt}` | Download generated file |
| `DELETE /api/jobs/{id}` | Delete job + files |
| `GET /api/health` | Health probe |

Job status flow: `pending → extracting → transcribing → processing →
generating_pdf → completed` (or `failed` with `error_message`).
