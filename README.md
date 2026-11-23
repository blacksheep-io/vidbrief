# VidBrief

> **Hours of content. Minutes of understanding.**  
> An AI-powered video and audio knowledge platform that transforms long-form videos, podcasts, lectures, tutorials, and meeting recordings into structured, publication-grade reading documents.

---

## 1. Product Overview

VidBrief solves a universal productivity problem: users shouldn't have to watch a 2-hour lecture, seminar, tutorial, or meeting recording just to extract its essential insights.

With VidBrief, users can paste a YouTube URL or upload an audio/video file (MP4, MP3, WAV) and receive a beautifully structured, typeset reading document with:
- **Hierarchical AI Summarization** at 3 configurable reading depths (Quick Brief, Smart Notes, Detailed Notes).
- **Executive Summaries, Key Takeaways, Terminology Glossaries, and Topic Breakdowns**.
- **Accurate Timestamps** referencing the original source.
- **Bilingual English & বাংলা (Bengali)** Unicode support throughout.
- **Typeset PDF Documents** generated with embedded Noto Sans Bengali TrueType fonts.
- **Transcript and Subtitle Exports** in TXT and SRT formats.

---

## 2. Core Architecture

VidBrief is architected as an asynchronous modular monolith with dedicated background worker processing:

```
┌─────────────────────────┐          HTTP / JSON          ┌───────────────────────────┐
│     React Frontend      │ ────────────────────────────▶ │     FastAPI Backend       │
│  (Vite + Tailwind v4 +  │                               │    (Async SQLAlchemy +    │
│     Framer Motion)      │ ◀──────────────────────────── │      Pydantic v2)         │
└─────────────────────────┘       Live Stage Polling      └─────────────┬─────────────┘
                                                                        │
                                                                 RPUSH  │  Job ID
                                                                        ▼
                                                          ┌───────────────────────────┐
                                                          │     Redis Job Queue       │
                                                          │  ("vidbrief:job_queue")   │
                                                          └─────────────┬─────────────┘
                                                                        │
                                                                 BRPOP  │  Worker Loop
                                                                        ▼
                                                          ┌───────────────────────────┐
                                                          │    Background Worker      │
                                                          │ 1. Extract/DownSub/yt-dlp │
                                                          │ 2. Whisper Transcription  │
                                                          │ 3. Chunked LLM Synthesis  │
                                                          │ 4. ReportLab PDF Export   │
                                                          └───────────────────────────┘
```

---

## 3. Technology Stack

- **Frontend:**
  - React 19, TypeScript, Vite 8
  - Tailwind CSS v4 with custom warm editorial theme + dark mode
  - Framer Motion for smooth transitions
  - Lucide React icons
  - React Dropzone for file uploads
  - React Hot Toast for responsive notifications
  - Axios for type-safe API communication
- **Backend:**
  - Python 3.12, FastAPI (async), Uvicorn
  - SQLAlchemy 2.0 (asyncio) + asyncpg (PostgreSQL) / aiosqlite (SQLite)
  - Alembic for database migrations
  - Redis 7 for reliable async job queueing
  - yt-dlp & DownSub Provider for YouTube captions
  - faster-whisper (CTranslate2) for local speech-to-text
  - ReportLab with Noto Sans Bengali TrueType fonts for native PDF generation
- **AI Intelligence:**
  - Multi-provider LLM abstraction: **OpenAI** (`gpt-4o`, `gpt-4o-mini`), **Google Gemini** (`gemini-2.0-flash`, `gemini-1.5-pro`), and **Anthropic** (`claude-3-5-haiku`, `claude-3-5-sonnet`)
  - Hierarchical chunking & synthesis engine with anti-hallucination constraints
- **Infrastructure & Portability:**
  - Docker Compose (PostgreSQL 16 + Redis 7)
  - Windows automation scripts (`setup.bat`, `start.bat`, `stop.bat`, `setup.ps1`, `start.ps1`, `stop.ps1`)
  - Clean portable archive builder (`create_portable_zip.py`)

---

## 4. Reading Depths

VidBrief provides three distinct reading depths:

1. **⚡ Quick Brief (~1–2 pages)**
   - The central thesis and core arguments
   - Actionable conclusions and high-level takeaways
   - Ideal for executive scanning and rapid filtering
2. **📖 Smart Notes (~3–5 pages) — *Default***
   - Topic-by-topic structured explanations
   - Real-world examples, case studies, and supporting points
   - Technical definitions and glossaries
   - Direct source timestamps
3. **📑 Detailed Notes (~6+ pages)**
   - Comprehensive concept coverage
   - Nuances, edge cases, formulas, and full arguments
   - Ideal for intensive technical study and academic seminars

---

## 5. Quick Start (Windows)

VidBrief includes turnkey Windows scripts for one-click setup and execution:

### Automated Setup
Double-click `setup.bat` (or run in PowerShell):
```powershell
.\setup.ps1
```
This script automatically:
1. Detects Python 3.11/3.12 and Node.js
2. Creates the Python virtual environment (`.venv`)
3. Installs backend and frontend dependencies
4. Creates `.env` from `.env.example`
5. Initializes storage directories

### Launching the Application
Double-click `start.bat` (or run in PowerShell):
```powershell
.\start.ps1
```
This starts:
- **Web UI:** [http://localhost:5173](http://localhost:5173)
- **Backend API:** [http://localhost:8000](http://localhost:8000)
- **Interactive API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Background Worker:** Queue listener for media processing

### Stopping Services
Double-click `stop.bat` (or run `.\stop.ps1`).

---

## 6. Docker & Cross-Machine Portability

### Running with Docker Compose
For environments with Docker:
```bash
docker compose up -d
```
Starts PostgreSQL 16 on port 5432 and Redis 7 on port 6379.

### Generating a Clean Portable ZIP
To transfer VidBrief to another computer without `node_modules`, virtualenvs, or temp caches:
```bash
py -3.12 create_portable_zip.py
```
This generates `vidbrief-portable.zip` (~0.72 MB) containing all source code, configurations, setup scripts, fonts, and database migrations.

---

## 7. Testing

VidBrief comes with an automated test suite verifying extraction, AI chunking, PDF generation, and the processing pipeline with SQLite:
```powershell
py -3.12 run_tests.py
```
**28/28 tests passed** in ~0.5s with zero external services required.

---

## 8. API Reference

All endpoints are documented interactively at `/docs`:

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/uploads` | Multipart file upload (MP4/MP3/WAV, up to 500 MB) |
| `POST` | `/api/jobs` | Create and enqueue processing job (YouTube URL or file) |
| `GET` | `/api/jobs` | List recent jobs with pagination & status filters |
| `GET` | `/api/jobs/{id}` | Real-time status, metadata, and stage details |
| `POST` | `/api/jobs/{id}/retry` | Re-enqueue a failed job |
| `GET` | `/api/jobs/{id}/transcript` | Full transcript text and time-indexed segments |
| `GET` | `/api/jobs/{id}/document` | Structured summary, sections, takeaways, and topics |
| `GET` | `/api/jobs/{id}/download/{format}` | Download generated output (`pdf`, `txt`, `srt`) |
| `DELETE` | `/api/jobs/{id}` | Delete job record and associated storage files |
| `GET` | `/api/health` | Health probe |

---

## 9. License & Credits

Developed with precision for high-efficiency learning and research.
