/* ============================================================
   VidBrief — Application Constants
   Exact alignment with backend models and schemas
   ============================================================ */

import type {
  JobStatus,
  OutputLanguage,
  ReadingDepth,
  SourceLanguage,
  SourceType,
} from "@/types";

/* ─── Reading Depth Options ──────────────────────────────── */

export interface ReadingDepthOption {
  value: ReadingDepth;
  label: string;
  labelBn: string;
  badge: string;
  description: string;
  descriptionBn: string;
  estimatedPages: string;
  icon: string;
}

export const READING_DEPTHS: ReadingDepthOption[] = [
  {
    value: "quick_brief",
    label: "Quick Brief",
    labelBn: "সংক্ষিপ্ত সারসংক্ষেপ",
    badge: "1–2 Pages",
    description: "Core topic, key arguments, and essential takeaways for fast reading.",
    descriptionBn: "মূল বিষয়বস্তু, প্রধান যুক্তি এবং অতি প্রয়োজনীয় নির্যাস।",
    estimatedPages: "~1–2 pages",
    icon: "⚡",
  },
  {
    value: "smart_notes",
    label: "Smart Notes",
    labelBn: "স্মার্ট নোটস",
    badge: "Recommended",
    description: "Topic-by-topic explanations, supporting examples, definitions, and timestamps.",
    descriptionBn: "টপিকভিত্তিক বিস্তারিত ব্যাখ্যা, বাস্তব উদাহরণ ও গুরুত্বপূর্ণ সংজ্ঞাসহ নোট।",
    estimatedPages: "~3–5 pages",
    icon: "📖",
  },
  {
    value: "detailed_notes",
    label: "Detailed Notes",
    labelBn: "বিস্তারিত বিশ্লেষণ",
    badge: "Deep Dive",
    description: "Comprehensive coverage of all concepts, technical nuances, and edge cases.",
    descriptionBn: "সবগুলো বিষয়ের গভীর বিশ্লেষণ, প্রযুক্তিগত পরিভাষা ও সামগ্রিক আলোচনা।",
    estimatedPages: "~6+ pages",
    icon: "📑",
  },
];

/* ─── Language Options ───────────────────────────────────── */

export interface SourceLanguageOption {
  value: SourceLanguage;
  label: string;
  nativeLabel: string;
}

export const SOURCE_LANGUAGES: SourceLanguageOption[] = [
  { value: "auto", label: "Auto Detect", nativeLabel: "স্বয়ংক্রিয় সনাক্তকরণ" },
  { value: "en", label: "English", nativeLabel: "English" },
  { value: "bn", label: "Bangla", nativeLabel: "বাংলা" },
];

export interface OutputLanguageOption {
  value: OutputLanguage;
  label: string;
  nativeLabel: string;
}

export const OUTPUT_LANGUAGES: OutputLanguageOption[] = [
  { value: "same", label: "Same as source", nativeLabel: "মূল ভাষার অনুরূপ" },
  { value: "en", label: "English notes", nativeLabel: "English" },
  { value: "bn", label: "Bangla notes", nativeLabel: "বাংলা" },
];

/* ─── Processing Stages ──────────────────────────────────── */

export interface ProcessingStageInfo {
  id: JobStatus;
  label: string;
  labelBn: string;
  description: string;
  stepNumber: number;
}

export const PROCESSING_STAGES: Record<JobStatus, ProcessingStageInfo> = {
  pending: {
    id: "pending",
    label: "Queued",
    labelBn: "সারিবদ্ধ করা হচ্ছে",
    description: "Validating source and preparing processing pipeline…",
    stepNumber: 1,
  },
  uploading: {
    id: "uploading",
    label: "Uploading",
    labelBn: "আপলোড হচ্ছে",
    description: "Uploading media to secure staging storage…",
    stepNumber: 1,
  },
  extracting: {
    id: "extracting",
    label: "Extracting Transcript",
    labelBn: "ট্রান্সক্রিপ্ট সংগ্রহ হচ্ছে",
    description: "Fetching accurate timestamps and subtitle captions…",
    stepNumber: 2,
  },
  transcribing: {
    id: "transcribing",
    label: "Transcribing Audio",
    labelBn: "অডিও ট্রান্সক্রিপশন চলছে",
    description: "Transcribing speech to text with Whisper AI…",
    stepNumber: 3,
  },
  processing: {
    id: "processing",
    label: "AI Knowledge Synthesis",
    labelBn: "এআই নোট বিশ্লেষণ",
    description: "Normalizing transcripts, extracting topics, and structuring notes…",
    stepNumber: 4,
  },
  generating_pdf: {
    id: "generating_pdf",
    label: "Typesetting Documents",
    labelBn: "পিডিএফ প্রস্তুত করা হচ্ছে",
    description: "Generating polished PDF document and transcript files…",
    stepNumber: 5,
  },
  completed: {
    id: "completed",
    label: "Completed",
    labelBn: "সম্পন্ন",
    description: "Your structured reading document is ready for review and download.",
    stepNumber: 6,
  },
  failed: {
    id: "failed",
    label: "Failed",
    labelBn: "ব্যর্থ হয়েছে",
    description: "Processing could not be completed. You can review the error and retry.",
    stepNumber: 0,
  },
};

/* ─── File Upload ────────────────────────────────────────── */

export const SUPPORTED_AUDIO_EXTS = [".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"];
export const SUPPORTED_VIDEO_EXTS = [".mp4", ".mov", ".mkv", ".webm"];
export const SUPPORTED_EXTS = [...SUPPORTED_AUDIO_EXTS, ...SUPPORTED_VIDEO_EXTS];

export const ACCEPTED_DROPZONE_TYPES: Record<string, string[]> = {
  "audio/*": SUPPORTED_AUDIO_EXTS,
  "video/*": SUPPORTED_VIDEO_EXTS,
};

/** Maximum file size in bytes (500 MB) */
export const MAX_FILE_SIZE = 500 * 1024 * 1024;
export const MAX_FILE_SIZE_LABEL = "500 MB";

/* ─── Source Types ───────────────────────────────────────── */

export interface SourceTypeOption {
  value: SourceType;
  label: string;
  labelBn: string;
  description: string;
  icon: string;
}

export const SOURCE_TYPES: SourceTypeOption[] = [
  {
    value: "youtube",
    label: "YouTube Video",
    labelBn: "ইউটিউব ভিডিও",
    description: "Paste any lecture, podcast, seminar, or tutorial link",
    icon: "youtube",
  },
  {
    value: "upload",
    label: "Upload File",
    labelBn: "অডিও/ভিডিও ফাইল",
    description: "Upload MP4, MP3, WAV, or recording (up to 500 MB)",
    icon: "upload-cloud",
  },
];

/* ─── Polling ────────────────────────────────────────────── */

export const JOB_POLL_INTERVAL = 2500;

export const ACTIVE_JOB_STATUSES = new Set<JobStatus>([
  "pending",
  "uploading",
  "extracting",
  "transcribing",
  "processing",
  "generating_pdf",
]);

/* ─── App Meta ───────────────────────────────────────────── */

export const APP_NAME = "VidBrief";
export const APP_TAGLINE = "Hours of content. Minutes of understanding.";
export const APP_SUBTITLE =
  "Turn long videos, podcasts, lectures and recordings into clear, structured notes you can actually read.";
