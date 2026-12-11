# HANDOFF.md

> Authoritative snapshot of the VidBrief project.
> All components have been implemented, tested, and packaged.

## 1. Project Overview

VidBrief converts long-form video/audio content into publication-grade reading documents.
- Input: YouTube URL or uploaded media file (MP4, MP3, WAV up to 500 MB).
- Extraction: DownSub API provider with yt-dlp fallback; faster-whisper for speech transcription.
- AI Summarization: Hierarchical chunked LLM pipeline supporting OpenAI, Google Gemini, and Anthropic Claude at 3 reading depths (Quick Brief, Smart Notes, Detailed Notes).
- Document Output: Professionally formatted PDF (ReportLab with Noto Sans Bengali TrueType fonts), plain text (TXT), and subtitle captions (SRT).
- Frontend: Modern, warm editorial interface in React 19, Vite 8, Tailwind CSS v4, and Framer Motion with real-time stage progress polling and local document history.

## 2. Directory & Architecture

- **Root:** repository root (portable — scripts derive paths from their own location)
- **Frontend:** `frontend/` (React 19 + TypeScript + Vite + Tailwind CSS 4)
- **Backend:** `backend/` (FastAPI + SQLAlchemy 2.0 async + Redis worker)
- **Storage:** `storage/{uploads, outputs, temp}` (runtime storage)
- **Fonts:** `backend/app/services/pdf/fonts/` (Noto Sans Bengali TTFs)
- **Migrations:** `backend/migrations/` (Alembic async environment & version 001)
- **Portability:** `setup.bat`, `start.bat`, `stop.bat`, `setup.ps1`, `start.ps1`, `stop.ps1`, `create_portable_zip.py`, `vidbrief-portable.zip`

## 3. Verification & Test Summary

- **Completion pass 2026-11-29 (Linux, independently re-verified):** a boot-blocking
  FastAPI route bug (DELETE 204 + inferred response model) was found and fixed —
  the server previously could not start at all; `run_tests.py` and
  `create_portable_zip.py` were de-hardcoded from `C:/VidBrief`; dead deps
  (`rq`, `python-jose`, `passlib`) removed. See DEVELOPMENT_STATUS.md §Completion Pass.
- Backend pytest suite: **30/30 tests passed** (`run_tests.py`), incl. 2 new
  app-boot regression tests; live smoke test: `/api/health` and `/api/jobs` → 200.
- Frontend production build: **`tsc -b && vite build` exits 0** (~440ms).
- PDF generator: Verified with Noto Sans Bengali TrueType font registration.
- DownSub provider: Verified with API fallback and error handling.
- Multi-provider LLM: OpenAI, Google Gemini, and Anthropic Claude supported.
- Portable ZIP: Clean archive created (`vidbrief-portable.zip`, 0.72 MB).

## 4. How to Run

```powershell
# Setup
.\setup.ps1  # or setup.bat

# Launch
.\start.ps1  # or start.bat

# Test
py -3.12 run_tests.py

# Stop
.\stop.ps1   # or stop.bat
```
