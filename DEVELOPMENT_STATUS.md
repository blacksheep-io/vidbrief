# DEVELOPMENT_STATUS.md

Last updated: 2026-11-18 (session 1 — pipeline milestone)

## Current status

**Backend pipeline milestone COMPLETE.** VidBrief can now process jobs
end-to-end: a queued job is picked up by the worker, the transcript is
extracted (YouTube captions or local whisper transcription), summarized by an
LLM at the requested reading depth, and PDF/TXT/SRT outputs are generated and
stored. The REST API and the processing pipeline are covered by an automated
pytest suite that requires no external services.

## Completed milestones

| # | Milestone | Notes |
|---|---|---|
| 1 | Project scaffold (pre-existing) | FastAPI backend skeleton, full jobs API, Job model/schemas, AI engine, extraction providers, Vite frontend scaffold, docker-compose, `.env.example` |
| 2 | Backend processing pipeline | Worker + pipeline + PDF service + whisper import fix + tests + docs (this session) |

## Implemented and verified

- `POST /api/uploads`, `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`,
  retry / transcript / document / download / delete endpoints (pre-existing).
- Queue contract: job IDs pushed to Redis list `vidbrief:job_queue` by the API;
  consumed by `python -m app.workers.worker`.
- Pipeline stages with live DB status transitions:
  `pending → extracting → transcribing → processing → generating_pdf → completed`.
- Failure handling: jobs are marked `failed` with `error_message`; retry
  endpoint re-enqueues them.
- Transcript persistence: `transcript_text`, `transcript_segments` JSON,
  `detected_language`, `duration_seconds`, `title`.
- AI outputs: `summary_text`, `summary_sections`, `key_takeaways`, `topics`,
  `token_usage`.
- Output files: `{jobid}-transcript.txt`, `{jobid}-transcript.srt`,
  `{jobid}-summary.pdf` under `OUTPUT_DIR`.
- PDF generation via reportlab with optional TTF registration from
  `PDF_FONT_DIR` (Helvetica fallback).
- Whisper provider now imports correctly and runs transcription/ffmpeg in
  worker threads (event loop stays responsive).
- Tests: extraction parsing, AI engine (chunking, JSON fallback, synthesis,
  Bengali instructions), PDF smoke tests, full pipeline (success, failure,
  skip, missing job).
- Frontend scaffold build fixes: `@/*` path alias added to
  `tsconfig.app.json` + `vite.config.ts` (imports in `lib/*` never compiled
  before), TS 7 `baseUrl` removed, tsBuildInfoFile / vite cacheDir moved out
  of `node_modules` (sandbox-friendly), artifact dirs gitignored.

## Environment notes (this dev machine)

- The DSH sandbox denies sandboxed processes (and their children) from
  creating files/directories inside workspace **subfolders** and inside
  `node_modules`; the workspace root and temp areas work. `pytest` and
  `npm run build` therefore need sandbox approval / full access on this
  machine. On a normal machine this does not apply.
- PowerShell `Invoke-WebRequest`/`curl.exe` cannot reach pypi.org here;
  Python's urllib/pip can. Use Python for downloads.
- `npm.ps1` is blocked by PowerShell execution policy — call `npm.cmd`
  instead (or set process-scoped `Set-ExecutionPolicy -Scope Process Bypass`).

## Incomplete features / known gaps

- **Frontend UI:** `frontend/src/App.tsx` is still the Vite demo scaffold.
  Prepared `lib/api.ts`, `lib/constants.ts`, `lib/utils.ts`, `types/index.ts`
  exist but are **contractually out of sync with the backend** (envelope shape,
  `/jobs/upload` vs `/uploads`+`/jobs`, download path, status and
  reading-depth enums, camelCase vs snake_case). Aligning and building the UI
  is the next milestone.
- **Google LLM provider:** engine code path exists but `google-genai` is not
  in `requirements.txt` (adds runtime cost; add when needed).
- **Anthropic provider:** listed in `.env.example` but not implemented in the
  AI engine.
- **Alembic migration:** `migrations/versions/` is empty; dev relies on
  `Base.metadata.create_all` in the lifespan. Generate an initial migration
  before production use.
- **RQ dependency:** `rq==2.1.0` is pinned in requirements but unused (the
  queue is a custom Redis list). Candidate for removal.
- **Rate limiting / auth:** none (single-user local tool for now).
- **End-to-end live run:** not performed on this machine — no Docker, no
  ffmpeg, no LLM API keys here. The pipeline logic is verified via tests with
  fakes; a real run needs Redis + Postgres + API keys + ffmpeg (for video).

## Known bugs

- None open in the tested code paths. Pre-existing oddities noted in the
  baseline: `engine.py` has a redundant `except (JSONDecodeError, Exception)`
  and the Google branch's SDK import is untested.

## Test results (2026-11-18)

- `backend`: **27/27 passed** (`pytest -q`, 0.68 s) — extraction, AI engine,
  PDF, pipeline (success/failure/skip/missing). On this sandboxed machine the
  run used `$env:TMP='C:\VidBrief'` and the suite's plain-mkdir temp fixture;
  see README "Testing".
- `frontend`: **`npm run build` exits 0** (tsc -b + vite build) — scaffold
  compiles with the `@` alias and native config loader.

## Current development priorities

1. **Frontend UI milestone** — align the TS types/api client with the real
   backend contract, then build the VidBrief UI (source input, options,
   job progress, document view, downloads) preserving the bilingual
   EN/BN identity hinted at in `constants.ts`.
2. Live end-to-end verification on a Docker-capable machine.
3. Initial Alembic migration.
4. Optional: Google/Anthropic provider completion.

## Next recommended task

Start the **frontend contract alignment + UI** milestone:
rewrite `types/index.ts` and `lib/api.ts` to match the backend API exactly,
replace the scaffold `App.tsx` with the VidBrief app shell (home → options →
progress → results), and keep `utils.ts`/`constants.ts` helpers.
