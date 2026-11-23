import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { 
  UploadCloud, 
  Sparkles, 
  FileAudio, 
  FileVideo, 
  X, 
  Check, 
  Info, 
  ArrowRight,
  SlidersHorizontal
} from "lucide-react";
import { 
  READING_DEPTHS, 
  SOURCE_LANGUAGES, 
  OUTPUT_LANGUAGES, 
  MAX_FILE_SIZE, 
  MAX_FILE_SIZE_LABEL,
  ACCEPTED_DROPZONE_TYPES 
} from "@/lib/constants";
import { isValidYouTubeUrl, formatFileSize } from "@/lib/utils";
import type { 
  SourceType, 
  ReadingDepth, 
  SourceLanguage, 
  OutputLanguage, 
  ProcessingOptions, 
  CreateJobPayload 
} from "@/types";
import toast from "react-hot-toast";

interface WorkspaceProps {
  onSubmit: (payload: CreateJobPayload, file?: File) => Promise<void>;
  isSubmitting: boolean;
  uploadProgress?: number;
}

export const Workspace: React.FC<WorkspaceProps> = ({
  onSubmit,
  isSubmitting,
  uploadProgress = 0,
}) => {
  // Source State
  const [sourceType, setSourceType] = useState<SourceType>("youtube");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Configuration State
  const [readingDepth, setReadingDepth] = useState<ReadingDepth>("smart_notes");
  const [sourceLanguage, setSourceLanguage] = useState<SourceLanguage>("auto");
  const [outputLanguage, setOutputLanguage] = useState<OutputLanguage>("same");

  // Options State
  const [options, setOptions] = useState<ProcessingOptions>({
    include_timestamps: true,
    preserve_examples: true,
    extract_definitions: true,
    include_takeaways: true,
  });

  const [showAdvanced, setShowAdvanced] = useState(false);

  // Dropzone Handler
  const onDrop = useCallback((acceptedFiles: File[], fileRejections: unknown[]) => {
    if (fileRejections && fileRejections.length > 0) {
      toast.error("Please upload a supported MP4, MP3, WAV or media file under 500 MB.");
      return;
    }
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      if (file.size > MAX_FILE_SIZE) {
        toast.error(`File exceeds maximum size of ${MAX_FILE_SIZE_LABEL}.`);
        return;
      }
      setSelectedFile(file);
      toast.success(`Selected ${file.name} (${formatFileSize(file.size)})`);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_DROPZONE_TYPES,
    maxFiles: 1,
    maxSize: MAX_FILE_SIZE,
    disabled: isSubmitting,
  });

  // Submission Handler
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (sourceType === "youtube") {
      const cleanUrl = youtubeUrl.trim();
      if (!cleanUrl) {
        toast.error("Please enter a YouTube video URL.");
        return;
      }
      if (!isValidYouTubeUrl(cleanUrl)) {
        toast.error("Please enter a valid YouTube URL (e.g., youtube.com/watch?v=... or youtu.be/...)");
        return;
      }

      const payload: CreateJobPayload = {
        source_type: "youtube",
        source_url: cleanUrl,
        reading_depth: readingDepth,
        source_language: sourceLanguage,
        output_language: outputLanguage,
        options,
      };

      await onSubmit(payload);
    } else {
      if (!selectedFile) {
        toast.error("Please select or drop an audio/video file.");
        return;
      }

      const payload: CreateJobPayload = {
        source_type: "upload",
        original_filename: selectedFile.name,
        reading_depth: readingDepth,
        source_language: sourceLanguage,
        output_language: outputLanguage,
        options,
      };

      await onSubmit(payload, selectedFile);
    }
  };

  return (
    <div id="workspace" className="max-w-4xl mx-auto px-4 sm:px-6">
      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Card: Source Selection */}
        <div 
          className="rounded-2xl border p-5 sm:p-7 shadow-card transition-colors duration-200"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderColor: "var(--border-subtle)",
          }}
        >
          {/* Section Header */}
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="font-editorial text-2xl font-medium tracking-tight" style={{ color: "var(--text-primary)" }}>
                1. Select Source Content
              </h2>
              <p className="text-xs sm:text-sm mt-0.5" style={{ color: "var(--text-secondary)" }}>
                Provide a YouTube link or upload your media recording.
              </p>
            </div>

            {/* Source Type Toggle */}
            <div 
              className="flex items-center p-1 rounded-lg border text-xs font-medium"
              style={{
                backgroundColor: "var(--bg-subtle)",
                borderColor: "var(--border-subtle)",
              }}
            >
              <button
                type="button"
                onClick={() => setSourceType("youtube")}
                disabled={isSubmitting}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md transition-all ${
                  sourceType === "youtube" ? "shadow-sm font-semibold" : "opacity-70 hover:opacity-100"
                }`}
                style={{
                  backgroundColor: sourceType === "youtube" ? "var(--bg-surface)" : "transparent",
                  color: sourceType === "youtube" ? "var(--text-primary)" : "var(--text-secondary)",
                }}
              >
                <svg className="w-3.5 h-3.5 text-red-500 fill-current" viewBox="0 0 24 24">
                  <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                </svg>
                <span>YouTube URL</span>
              </button>

              <button
                type="button"
                onClick={() => setSourceType("upload")}
                disabled={isSubmitting}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md transition-all ${
                  sourceType === "upload" ? "shadow-sm font-semibold" : "opacity-70 hover:opacity-100"
                }`}
                style={{
                  backgroundColor: sourceType === "upload" ? "var(--bg-surface)" : "transparent",
                  color: sourceType === "upload" ? "var(--text-primary)" : "var(--text-secondary)",
                }}
              >
                <UploadCloud className="w-3.5 h-3.5 text-indigo-500" />
                <span>Upload File</span>
              </button>
            </div>
          </div>

          {/* Source Input Body */}
          {sourceType === "youtube" ? (
            <div className="space-y-3">
              <div className="relative">
                <input
                  type="url"
                  placeholder="Paste YouTube link (e.g., https://www.youtube.com/watch?v=...)"
                  value={youtubeUrl}
                  onChange={(e) => setYoutubeUrl(e.target.value)}
                  disabled={isSubmitting}
                  className="w-full px-4 py-3.5 pr-10 rounded-xl border text-sm sm:text-base outline-none transition-all"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-strong)",
                    color: "var(--text-primary)",
                  }}
                />
                {youtubeUrl && (
                  <button
                    type="button"
                    onClick={() => setYoutubeUrl("")}
                    className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-gray-400 hover:text-gray-600"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
              <div className="flex items-center justify-between text-xs px-1" style={{ color: "var(--text-muted)" }}>
                <span>Supports lectures, podcasts, tutorials, webinars, and seminars with captions.</span>
                <span className="font-mono">YouTube URL</span>
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200 ${
                  isDragActive ? "border-indigo-500 scale-[0.99]" : "hover:border-indigo-400"
                }`}
                style={{
                  backgroundColor: isDragActive ? "var(--accent-subtle)" : "var(--bg-canvas)",
                  borderColor: isDragActive ? "var(--accent)" : "var(--border-strong)",
                }}
              >
                <input {...getInputProps()} />
                <div className="max-w-md mx-auto flex flex-col items-center">
                  <div 
                    className="w-12 h-12 rounded-full flex items-center justify-center mb-3"
                    style={{
                      backgroundColor: "var(--accent-subtle)",
                      color: "var(--accent)",
                    }}
                  >
                    <UploadCloud className="w-6 h-6" />
                  </div>
                  {selectedFile ? (
                    <div className="space-y-1">
                      <div className="flex items-center justify-center gap-2">
                        {selectedFile.type.startsWith("video") ? (
                          <FileVideo className="w-4 h-4 text-indigo-500" />
                        ) : (
                          <FileAudio className="w-4 h-4 text-emerald-500" />
                        )}
                        <span className="font-medium text-sm text-primary truncate max-w-xs">
                          {selectedFile.name}
                        </span>
                      </div>
                      <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                        {formatFileSize(selectedFile.size)} • Click or drop another file to replace
                      </p>
                    </div>
                  ) : (
                    <>
                      <p className="text-sm font-medium" style={{ color: "var(--text-primary)" }}>
                        {isDragActive ? "Drop the file here…" : "Drag & drop audio or video file, or browse"}
                      </p>
                      <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                        MP4, MP3, WAV, M4A, MKV, WebM up to {MAX_FILE_SIZE_LABEL}
                      </p>
                    </>
                  )}
                </div>
              </div>

              {/* Upload Progress Bar if active */}
              {isSubmitting && uploadProgress > 0 && uploadProgress < 100 && (
                <div className="space-y-1.5 p-3 rounded-lg border"
                  style={{
                    backgroundColor: "var(--bg-subtle)",
                    borderColor: "var(--border-subtle)",
                  }}
                >
                  <div className="flex justify-between text-xs font-mono font-medium" style={{ color: "var(--text-secondary)" }}>
                    <span>Uploading media…</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="w-full bg-gray-200 dark:bg-gray-700 h-2 rounded-full overflow-hidden">
                    <div 
                      className="h-full rounded-full transition-all duration-300"
                      style={{
                        width: `${uploadProgress}%`,
                        backgroundColor: "var(--accent)",
                      }}
                    />
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Card: Reading Depth Configuration */}
        <div 
          className="rounded-2xl border p-5 sm:p-7 shadow-card transition-colors duration-200"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderColor: "var(--border-subtle)",
          }}
        >
          <div className="mb-5">
            <h2 className="font-editorial text-2xl font-medium tracking-tight" style={{ color: "var(--text-primary)" }}>
              2. Choose Reading Depth
            </h2>
            <p className="text-xs sm:text-sm mt-0.5" style={{ color: "var(--text-secondary)" }}>
              Select how comprehensive and granular you want the knowledge document to be.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
            {READING_DEPTHS.map((depth) => {
              const isSelected = readingDepth === depth.value;
              return (
                <div
                  key={depth.value}
                  onClick={() => !isSubmitting && setReadingDepth(depth.value)}
                  className={`p-4 rounded-xl border text-left cursor-pointer transition-all duration-200 flex flex-col justify-between relative ${
                    isSelected ? "shadow-sm ring-2 ring-indigo-500/20" : "hover:border-gray-400"
                  }`}
                  style={{
                    backgroundColor: isSelected ? "var(--accent-subtle)" : "var(--bg-canvas)",
                    borderColor: isSelected ? "var(--accent)" : "var(--border-subtle)",
                  }}
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xl">{depth.icon}</span>
                      <span 
                        className={`text-[10px] font-mono uppercase tracking-wider px-2 py-0.5 rounded font-semibold ${
                          isSelected ? "bg-indigo-600 text-white" : ""
                        }`}
                        style={{
                          backgroundColor: isSelected ? "var(--accent)" : "var(--bg-subtle)",
                          color: isSelected ? "var(--accent-fg)" : "var(--text-muted)",
                        }}
                      >
                        {depth.badge}
                      </span>
                    </div>

                    <h3 className="font-semibold text-sm sm:text-base mb-0.5" style={{ color: "var(--text-primary)" }}>
                      {depth.label}
                    </h3>
                    <div className="font-bengali text-xs mb-2 opacity-80" style={{ color: "var(--accent)" }}>
                      {depth.labelBn}
                    </div>

                    <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                      {depth.description}
                    </p>
                  </div>

                  <div className="mt-4 pt-2.5 border-t flex items-center justify-between text-[11px] font-mono"
                    style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
                  >
                    <span>{depth.estimatedPages}</span>
                    {isSelected && (
                      <span className="flex items-center gap-1 font-semibold" style={{ color: "var(--accent)" }}>
                        <Check className="w-3.5 h-3.5" /> Selected
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Card: Languages & Options */}
        <div 
          className="rounded-2xl border p-5 sm:p-7 shadow-card transition-colors duration-200"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderColor: "var(--border-subtle)",
          }}
        >
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="font-editorial text-2xl font-medium tracking-tight" style={{ color: "var(--text-primary)" }}>
                3. Languages & Synthesis Options
              </h2>
              <p className="text-xs sm:text-sm mt-0.5" style={{ color: "var(--text-secondary)" }}>
                Bilingual support for English, Bangla, and mixed code-switching content.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="text-xs font-medium flex items-center gap-1 px-2.5 py-1.5 rounded border hover:opacity-80 transition-opacity"
              style={{
                backgroundColor: "var(--bg-subtle)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-secondary)",
              }}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>{showAdvanced ? "Hide Controls" : "Customize"}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
            {/* Source Language */}
            <div>
              <label className="block text-xs font-mono uppercase tracking-wider font-semibold mb-1.5" style={{ color: "var(--text-muted)" }}>
                Source Spoken Language
              </label>
              <select
                value={sourceLanguage}
                onChange={(e) => setSourceLanguage(e.target.value as SourceLanguage)}
                disabled={isSubmitting}
                className="w-full px-3 py-2.5 rounded-lg border text-sm outline-none font-medium transition-colors"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: "var(--border-strong)",
                  color: "var(--text-primary)",
                }}
              >
                {SOURCE_LANGUAGES.map((lang) => (
                  <option key={lang.value} value={lang.value}>
                    {lang.label} ({lang.nativeLabel})
                  </option>
                ))}
              </select>
            </div>

            {/* Output Language */}
            <div>
              <label className="block text-xs font-mono uppercase tracking-wider font-semibold mb-1.5" style={{ color: "var(--text-muted)" }}>
                Document Output Language
              </label>
              <select
                value={outputLanguage}
                onChange={(e) => setOutputLanguage(e.target.value as OutputLanguage)}
                disabled={isSubmitting}
                className="w-full px-3 py-2.5 rounded-lg border text-sm outline-none font-medium transition-colors"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: "var(--border-strong)",
                  color: "var(--text-primary)",
                }}
              >
                {OUTPUT_LANGUAGES.map((lang) => (
                  <option key={lang.value} value={lang.value}>
                    {lang.label} ({lang.nativeLabel})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Granular Options Checkboxes */}
          {showAdvanced && (
            <div className="mt-5 pt-4 border-t grid grid-cols-1 sm:grid-cols-2 gap-3"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              <label className="flex items-center gap-2.5 p-2.5 rounded-lg border cursor-pointer text-xs select-none"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: options.include_timestamps ? "var(--accent)" : "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
              >
                <input
                  type="checkbox"
                  checked={options.include_timestamps}
                  onChange={(e) => setOptions({ ...options, include_timestamps: e.target.checked })}
                  className="rounded text-indigo-600 focus:ring-0"
                />
                <div>
                  <span className="font-semibold block">Include Timestamps</span>
                  <span className="text-[11px] block" style={{ color: "var(--text-muted)" }}>
                    Preserves original video/audio timestamp references
                  </span>
                </div>
              </label>

              <label className="flex items-center gap-2.5 p-2.5 rounded-lg border cursor-pointer text-xs select-none"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: options.preserve_examples ? "var(--accent)" : "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
              >
                <input
                  type="checkbox"
                  checked={options.preserve_examples}
                  onChange={(e) => setOptions({ ...options, preserve_examples: e.target.checked })}
                  className="rounded text-indigo-600 focus:ring-0"
                />
                <div>
                  <span className="font-semibold block">Preserve Examples & Demos</span>
                  <span className="text-[11px] block" style={{ color: "var(--text-muted)" }}>
                    Retains real-world illustrations and case studies
                  </span>
                </div>
              </label>

              <label className="flex items-center gap-2.5 p-2.5 rounded-lg border cursor-pointer text-xs select-none"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: options.extract_definitions ? "var(--accent)" : "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
              >
                <input
                  type="checkbox"
                  checked={options.extract_definitions}
                  onChange={(e) => setOptions({ ...options, extract_definitions: e.target.checked })}
                  className="rounded text-indigo-600 focus:ring-0"
                />
                <div>
                  <span className="font-semibold block">Extract Key Definitions</span>
                  <span className="text-[11px] block" style={{ color: "var(--text-muted)" }}>
                    Creates dedicated terminology & glossary definitions
                  </span>
                </div>
              </label>

              <label className="flex items-center gap-2.5 p-2.5 rounded-lg border cursor-pointer text-xs select-none"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: options.include_takeaways ? "var(--accent)" : "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
              >
                <input
                  type="checkbox"
                  checked={options.include_takeaways}
                  onChange={(e) => setOptions({ ...options, include_takeaways: e.target.checked })}
                  className="rounded text-indigo-600 focus:ring-0"
                />
                <div>
                  <span className="font-semibold block">Generate Key Takeaways</span>
                  <span className="text-[11px] block" style={{ color: "var(--text-muted)" }}>
                    Summarizes actionable executive points at the top
                  </span>
                </div>
              </label>
            </div>
          )}
        </div>

        {/* Submit Action */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
          <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-muted)" }}>
            <Info className="w-4 h-4 shrink-0" />
            <span>Asynchronous job processing with real-time status updates and PDF generation.</span>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full sm:w-auto px-8 py-3.5 rounded-xl font-medium text-sm sm:text-base flex items-center justify-center gap-2 shadow-md transition-all duration-200 hover:opacity-95 hover:shadow-lg active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
            style={{
              backgroundColor: "var(--accent)",
              color: "var(--accent-fg)",
            }}
          >
            {isSubmitting ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Creating Job…</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Generate Knowledge Brief</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
