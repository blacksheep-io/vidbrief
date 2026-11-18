/* ============================================================
   VidBrief — Core Type Definitions
   ============================================================ */

/** Possible states a processing job can be in */
export type JobStatus =
  | "pending"
  | "downloading"
  | "transcribing"
  | "generating"
  | "completed"
  | "failed";

/** How deep the AI summary should go */
export type ReadingDepth = "brief" | "standard" | "detailed" | "comprehensive";

/** Where the source content comes from */
export type SourceType = "youtube" | "upload" | "url";

/** Supported output / input languages */
export type Language =
  | "en"
  | "bn"
  | "hi"
  | "es"
  | "fr"
  | "de"
  | "ja"
  | "ko"
  | "zh"
  | "ar"
  | "pt"
  | "ru";

/** Granular processing stage within a job */
export interface ProcessingStage {
  id: string;
  label: string;
  description: string;
  status: "waiting" | "active" | "completed" | "failed";
  progress?: number;
  startedAt?: string;
  completedAt?: string;
}

/** Options the user selects before submitting a job */
export interface ProcessingOptions {
  readingDepth: ReadingDepth;
  language: Language;
  includeTimestamps: boolean;
  includeKeyTerms: boolean;
  customPrompt?: string;
}

/** A single segment of a transcript */
export interface TranscriptSegment {
  id: string;
  start: number;
  end: number;
  text: string;
  speaker?: string;
  confidence?: number;
}

/** A section of the generated document */
export interface DocumentSection {
  id: string;
  type: "title" | "summary" | "key_points" | "detailed" | "terms" | "references" | "custom";
  heading: string;
  content: string;
  order: number;
}

/** The main Job model returned from the API */
export interface Job {
  id: string;
  title: string;
  status: JobStatus;
  sourceType: SourceType;
  sourceUrl?: string;
  sourceFileName?: string;
  thumbnailUrl?: string;
  duration?: number;
  options: ProcessingOptions;
  stages: ProcessingStage[];
  progress: number;
  transcript?: TranscriptSegment[];
  document?: DocumentSection[];
  errorMessage?: string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string;
}

/** Payload for creating a new job from a URL */
export interface CreateJobPayload {
  sourceType: SourceType;
  sourceUrl?: string;
  options: ProcessingOptions;
}

/** Standard API success envelope */
export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
}

/** Standard API error shape */
export interface ApiError {
  success: false;
  message: string;
  code?: string;
  details?: Record<string, string[]>;
  status: number;
}

/** Pagination metadata */
export interface PaginationMeta {
  page: number;
  perPage: number;
  total: number;
  totalPages: number;
}

/** Paginated response envelope */
export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  meta: PaginationMeta;
}
