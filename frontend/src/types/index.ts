/* ============================================================
   VidBrief — Core Type Definitions
   Mirrors the backend API contracts 1:1 (backend/app/schemas/job.py,
   backend/app/models/job.py). The API returns raw JSON objects — there is
   NO `{success, data}` envelope.
   ============================================================ */

/** Where the source content comes from */
export type SourceType = "youtube" | "upload";

/** Possible states a processing job can be in (backend JobStatus enum) */
export type JobStatus =
  | "pending"
  | "uploading"
  | "extracting"
  | "transcribing"
  | "processing"
  | "generating_pdf"
  | "completed"
  | "failed";

/** How deep the AI summary should go (backend ReadingDepth enum) */
export type ReadingDepth = "quick_brief" | "smart_notes" | "detailed_notes";

/** Source language selection (backend SourceLanguageEnum) */
export type SourceLanguage = "auto" | "en" | "bn";

/** Output language selection (backend OutputLanguageEnum) */
export type OutputLanguage = "same" | "en" | "bn";

/** Downloadable output formats (backend download endpoint path param) */
export type DownloadFormat = "pdf" | "txt" | "srt";

/** Optional processing flags submitted with a job */
export interface ProcessingOptions {
  include_timestamps: boolean;
  preserve_examples: boolean;
  extract_definitions: boolean;
  include_takeaways: boolean;
}

/** Payload for POST /api/jobs (backend JobCreate schema) */
export interface CreateJobPayload {
  source_type: SourceType;
  source_url?: string | null;
  file_path?: string | null;
  original_filename?: string | null;
  reading_depth: ReadingDepth;
  source_language: SourceLanguage;
  output_language: OutputLanguage;
  options: ProcessingOptions;
}

/** A single normalized transcript segment (backend transcription segments) */
export interface TranscriptSegmentPayload {
  start: number;
  end: number;
  text: string;
  speaker?: string | null;
  language?: string | null;
}

/** Shape stored in Job.transcript_segments (JSON column) */
export interface TranscriptSegments {
  segments: TranscriptSegmentPayload[];
}

/** A document subsection (backend DocumentSection serialization) */
export interface SummarySubsection {
  title: string;
  content: string;
}

/** A document section (backend DocumentSection serialization) */
export interface SummarySection {
  title: string;
  content: string;
  section_type: string;
  subsections: SummarySubsection[];
}

/** A definition extracted from the content */
export interface Definition {
  term: string;
  definition: string;
}

/** Shape stored in Job.summary_sections (JSON column) */
export interface SummarySections {
  sections: SummarySection[];
  definitions: Definition[];
}

/** A detected topic with its mention count */
export interface Topic {
  name: string;
  mentioned_count: number;
}

/** The main Job model returned by the API (backend JobResponse schema) */
export interface Job {
  id: string;
  source_type: SourceType;
  source_url: string | null;
  original_filename: string | null;
  file_path: string | null;
  status: JobStatus;
  reading_depth: ReadingDepth;
  source_language: string | null;
  output_language: string | null;
  include_timestamps: boolean;
  preserve_examples: boolean;
  extract_definitions: boolean;
  include_takeaways: boolean;

  title: string | null;
  duration_seconds: number | null;
  detected_language: string | null;

  transcript_text: string | null;
  transcript_segments: TranscriptSegments | null;

  summary_text: string | null;
  summary_sections: SummarySections | null;
  key_takeaways: string[] | null;
  topics: Topic[] | null;

  pdf_path: string | null;
  txt_path: string | null;
  srt_path: string | null;

  error_message: string | null;

  processing_started_at: string | null;
  processing_completed_at: string | null;
  token_usage: Record<string, unknown> | null;

  created_at: string;
  updated_at: string | null;
}

/** Response of POST /api/uploads */
export interface UploadResponse {
  file_path: string;
  original_filename: string;
  size_bytes: number;
}

/** Response of GET /api/jobs/{id}/transcript */
export interface TranscriptResponse {
  job_id: string;
  title: string | null;
  detected_language: string | null;
  duration_seconds: number | null;
  transcript_text: string;
  transcript_segments: TranscriptSegments | null;
}

/** Response of GET /api/jobs/{id}/document */
export interface DocumentResponse {
  job_id: string;
  title: string | null;
  reading_depth: string;
  summary_text: string;
  summary_sections: SummarySections | null;
  key_takeaways: string[] | null;
  topics: Topic[] | null;
}

/** Response of GET /api/jobs */
export interface JobListResponse {
  jobs: Job[];
  total: number;
}

/** Normalized API error */
export interface ApiError {
  message: string;
  code?: string;
  details?: unknown;
  status: number;
}
