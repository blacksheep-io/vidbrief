/* ============================================================
   VidBrief — Application Constants
   ============================================================ */

import type { ReadingDepth, Language, SourceType } from "@/types";

/* ─── Reading Depth Options ──────────────────────────────── */

export interface ReadingDepthOption {
  value: ReadingDepth;
  label: string;
  labelBn: string;
  description: string;
  estimatedTime: string;
  icon: string;
}

export const READING_DEPTHS: ReadingDepthOption[] = [
  {
    value: "brief",
    label: "Brief",
    labelBn: "সংক্ষিপ্ত",
    description: "Quick 2-3 paragraph overview with the main takeaway.",
    estimatedTime: "~1 min read",
    icon: "⚡",
  },
  {
    value: "standard",
    label: "Standard",
    labelBn: "সাধারণ",
    description: "Balanced summary with key points and structure.",
    estimatedTime: "~3 min read",
    icon: "📄",
  },
  {
    value: "detailed",
    label: "Detailed",
    labelBn: "বিস্তারিত",
    description: "In-depth notes covering all topics with examples.",
    estimatedTime: "~8 min read",
    icon: "📋",
  },
  {
    value: "comprehensive",
    label: "Comprehensive",
    labelBn: "ব্যাপক",
    description: "Full knowledge document with key terms, quotes, and references.",
    estimatedTime: "~15 min read",
    icon: "📚",
  },
];

/* ─── Language Options ───────────────────────────────────── */

export interface LanguageOption {
  value: Language;
  label: string;
  nativeLabel: string;
  flag: string;
}

export const LANGUAGES: LanguageOption[] = [
  { value: "en", label: "English", nativeLabel: "English", flag: "🇺🇸" },
  { value: "bn", label: "Bengali", nativeLabel: "বাংলা", flag: "🇧🇩" },
  { value: "hi", label: "Hindi", nativeLabel: "हिन्दी", flag: "🇮🇳" },
  { value: "es", label: "Spanish", nativeLabel: "Español", flag: "🇪🇸" },
  { value: "fr", label: "French", nativeLabel: "Français", flag: "🇫🇷" },
  { value: "de", label: "German", nativeLabel: "Deutsch", flag: "🇩🇪" },
  { value: "ja", label: "Japanese", nativeLabel: "日本語", flag: "🇯🇵" },
  { value: "ko", label: "Korean", nativeLabel: "한국어", flag: "🇰🇷" },
  { value: "zh", label: "Chinese", nativeLabel: "中文", flag: "🇨🇳" },
  { value: "ar", label: "Arabic", nativeLabel: "العربية", flag: "🇸🇦" },
  { value: "pt", label: "Portuguese", nativeLabel: "Português", flag: "🇧🇷" },
  { value: "ru", label: "Russian", nativeLabel: "Русский", flag: "🇷🇺" },
];

/* ─── Processing Stages ──────────────────────────────────── */

export interface ProcessingStageInfo {
  id: string;
  label: string;
  description: string;
  icon: string;
}

export const PROCESSING_STAGES: ProcessingStageInfo[] = [
  {
    id: "downloading",
    label: "Fetching Source",
    description: "Downloading audio from the source…",
    icon: "📡",
  },
  {
    id: "transcribing",
    label: "Transcribing",
    description: "Converting speech to text with AI…",
    icon: "🎙️",
  },
  {
    id: "generating",
    label: "Generating Document",
    description: "Crafting your knowledge document…",
    icon: "✨",
  },
];

/* ─── File Upload ────────────────────────────────────────── */

export interface SupportedFileType {
  extension: string;
  mimeType: string;
  label: string;
}

export const SUPPORTED_FILE_TYPES: SupportedFileType[] = [
  { extension: ".mp3", mimeType: "audio/mpeg", label: "MP3" },
  { extension: ".wav", mimeType: "audio/wav", label: "WAV" },
  { extension: ".m4a", mimeType: "audio/mp4", label: "M4A" },
  { extension: ".ogg", mimeType: "audio/ogg", label: "OGG" },
  { extension: ".flac", mimeType: "audio/flac", label: "FLAC" },
  { extension: ".webm", mimeType: "audio/webm", label: "WebM" },
  { extension: ".mp4", mimeType: "video/mp4", label: "MP4" },
  { extension: ".mkv", mimeType: "video/x-matroska", label: "MKV" },
  { extension: ".avi", mimeType: "video/x-msvideo", label: "AVI" },
  { extension: ".mov", mimeType: "video/quicktime", label: "MOV" },
];

export const ACCEPTED_MIME_TYPES: Record<string, string[]> = {
  "audio/mpeg": [".mp3"],
  "audio/wav": [".wav"],
  "audio/mp4": [".m4a"],
  "audio/ogg": [".ogg"],
  "audio/flac": [".flac"],
  "audio/webm": [".webm"],
  "video/mp4": [".mp4"],
  "video/x-matroska": [".mkv"],
  "video/x-msvideo": [".avi"],
  "video/quicktime": [".mov"],
};

/** Maximum file size in bytes (500 MB) */
export const MAX_FILE_SIZE = 500 * 1024 * 1024;

/** Maximum file size as a human-readable string */
export const MAX_FILE_SIZE_LABEL = "500 MB";

/* ─── Source Types ───────────────────────────────────────── */

export interface SourceTypeOption {
  value: SourceType;
  label: string;
  description: string;
  icon: string;
}

export const SOURCE_TYPES: SourceTypeOption[] = [
  {
    value: "youtube",
    label: "YouTube",
    description: "Paste a YouTube video URL",
    icon: "🎬",
  },
  {
    value: "upload",
    label: "Upload File",
    description: "Upload an audio or video file",
    icon: "📁",
  },
  {
    value: "url",
    label: "Direct URL",
    description: "Link to any public media file",
    icon: "🔗",
  },
];

/* ─── Polling ────────────────────────────────────────────── */

/** How often to poll a processing job (ms) */
export const JOB_POLL_INTERVAL = 3000;

/** Status values considered "active" for polling */
export const ACTIVE_JOB_STATUSES = new Set([
  "pending",
  "downloading",
  "transcribing",
  "generating",
]);

/* ─── App Meta ───────────────────────────────────────────── */

export const APP_NAME = "VidBrief";
export const APP_TAGLINE = "Transform video & audio into structured knowledge";
