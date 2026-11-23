import React, { useState } from "react";
import { 
  FileDown, 
  Copy, 
  Check, 
  Clock, 
  BookOpen, 
  ListTree, 
  FileText, 
  Sparkles, 
  ExternalLink, 
  ArrowLeft,
  BookmarkCheck,
  CheckCircle2,
  Subtitles
} from "lucide-react";
import { formatDuration, formatDate } from "@/lib/utils";
import type { Job, DownloadFormat } from "@/types";
import toast from "react-hot-toast";

interface DocumentViewProps {
  job: Job;
  onDownload: (format: DownloadFormat) => Promise<void>;
  onNewBrief: () => void;
  isDownloading?: boolean;
}

export const DocumentView: React.FC<DocumentViewProps> = ({
  job,
  onDownload,
  onNewBrief,
  isDownloading,
}) => {
  const [activeTab, setActiveTab] = useState<"notes" | "takeaways" | "topics" | "transcript">("notes");
  const [copied, setCopied] = useState(false);

  // Copy whole document
  const handleCopy = () => {
    let text = `${job.title || "VidBrief Document"}\n\n`;
    if (job.summary_text) {
      text += `Executive Summary:\n${job.summary_text}\n\n`;
    }
    if (job.summary_sections?.sections) {
      job.summary_sections.sections.forEach((sec) => {
        text += `## ${sec.title}\n${sec.content}\n\n`;
        sec.subsections?.forEach((sub) => {
          text += `### ${sub.title}\n${sub.content}\n\n`;
        });
      });
    }
    navigator.clipboard.writeText(text);
    setCopied(true);
    toast.success("Document copied to clipboard!");
    setTimeout(() => setCopied(false), 2000);
  };

  const sections = job.summary_sections?.sections || [];
  const definitions = job.summary_sections?.definitions || [];
  const takeaways = job.key_takeaways || [];
  const topics = job.topics || [];
  const segments = job.transcript_segments?.segments || [];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      {/* Top Bar: Navigation & Action Buttons */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <button
          onClick={onNewBrief}
          className="text-xs font-medium px-3 py-1.5 rounded-lg border hover:opacity-80 flex items-center gap-1.5 transition-opacity"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderColor: "var(--border-subtle)",
            color: "var(--text-secondary)",
          }}
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>New Brief</span>
        </button>

        {/* Export / Download Group */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => onDownload("pdf")}
            disabled={isDownloading}
            className="px-3.5 py-1.5 rounded-lg font-medium text-xs flex items-center gap-1.5 text-white shadow-sm transition-all hover:opacity-90 active:scale-95"
            style={{ backgroundColor: "var(--accent)" }}
          >
            <FileDown className="w-3.5 h-3.5" />
            <span>Download PDF</span>
          </button>

          <button
            onClick={() => onDownload("txt")}
            disabled={isDownloading}
            className="px-3 py-1.5 rounded-lg font-medium text-xs border flex items-center gap-1.5 transition-all hover:opacity-80"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>TXT</span>
          </button>

          <button
            onClick={() => onDownload("srt")}
            disabled={isDownloading}
            className="px-3 py-1.5 rounded-lg font-medium text-xs border flex items-center gap-1.5 transition-all hover:opacity-80"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            <Subtitles className="w-3.5 h-3.5" />
            <span>SRT</span>
          </button>

          <button
            onClick={handleCopy}
            className="px-3 py-1.5 rounded-lg font-medium text-xs border flex items-center gap-1.5 transition-all hover:opacity-80"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>
        </div>
      </div>

      {/* Main Document Container (Paper style) */}
      <div 
        className="rounded-2xl border shadow-card overflow-hidden transition-colors duration-200"
        style={{
          backgroundColor: "var(--bg-surface)",
          borderColor: "var(--border-subtle)",
        }}
      >
        {/* Document Header Cover */}
        <div 
          className="p-6 sm:p-10 border-b relative"
          style={{
            backgroundColor: "var(--bg-canvas)",
            borderColor: "var(--border-subtle)",
          }}
        >
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <span 
              className="text-[10px] font-mono uppercase tracking-wider font-semibold px-2 py-0.5 rounded"
              style={{
                backgroundColor: "var(--accent-subtle)",
                color: "var(--accent)",
              }}
            >
              {job.reading_depth.replace("_", " ")}
            </span>

            {job.duration_seconds && job.duration_seconds > 0 && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded border flex items-center gap-1"
                style={{
                  backgroundColor: "var(--bg-surface)",
                  borderColor: "var(--border-subtle)",
                  color: "var(--text-muted)",
                }}
              >
                <Clock className="w-3 h-3" />
                {formatDuration(job.duration_seconds)}
              </span>
            )}

            {job.detected_language && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded border"
                style={{
                  backgroundColor: "var(--bg-surface)",
                  borderColor: "var(--border-subtle)",
                  color: "var(--text-muted)",
                }}
              >
                Lang: {job.detected_language.toUpperCase()}
              </span>
            )}

            {job.created_at && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded" style={{ color: "var(--text-muted)" }}>
                {formatDate(job.created_at)}
              </span>
            )}
          </div>

          <h1 className="font-editorial text-3xl sm:text-4xl md:text-5xl font-medium tracking-tight mb-3 leading-[1.15]"
            style={{ color: "var(--text-primary)" }}
          >
            {job.title || "Knowledge Document"}
          </h1>

          {job.source_url && (
            <div className="flex items-center gap-1.5 text-xs text-indigo-600 dark:text-indigo-400 mt-2">
              <ExternalLink className="w-3.5 h-3.5" />
              <a href={job.source_url} target="_blank" rel="noopener noreferrer" className="hover:underline truncate max-w-lg">
                {job.source_url}
              </a>
            </div>
          )}

          {job.original_filename && !job.source_url && (
            <div className="text-xs mt-2" style={{ color: "var(--text-muted)" }}>
              Source file: <span className="font-mono font-medium">{job.original_filename}</span>
            </div>
          )}
        </div>

        {/* Navigation Tabs */}
        <div className="border-b px-6 flex items-center gap-6 overflow-x-auto"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <button
            onClick={() => setActiveTab("notes")}
            className={`py-3.5 text-xs sm:text-sm font-medium border-b-2 transition-all flex items-center gap-2 whitespace-nowrap ${
              activeTab === "notes" ? "font-semibold" : "opacity-70 hover:opacity-100"
            }`}
            style={{
              borderColor: activeTab === "notes" ? "var(--accent)" : "transparent",
              color: activeTab === "notes" ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <BookOpen className="w-4 h-4" />
            <span>Structured Notes</span>
          </button>

          <button
            onClick={() => setActiveTab("takeaways")}
            className={`py-3.5 text-xs sm:text-sm font-medium border-b-2 transition-all flex items-center gap-2 whitespace-nowrap ${
              activeTab === "takeaways" ? "font-semibold" : "opacity-70 hover:opacity-100"
            }`}
            style={{
              borderColor: activeTab === "takeaways" ? "var(--accent)" : "transparent",
              color: activeTab === "takeaways" ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <BookmarkCheck className="w-4 h-4" />
            <span>Key Takeaways ({takeaways.length})</span>
          </button>

          <button
            onClick={() => setActiveTab("topics")}
            className={`py-3.5 text-xs sm:text-sm font-medium border-b-2 transition-all flex items-center gap-2 whitespace-nowrap ${
              activeTab === "topics" ? "font-semibold" : "opacity-70 hover:opacity-100"
            }`}
            style={{
              borderColor: activeTab === "topics" ? "var(--accent)" : "transparent",
              color: activeTab === "topics" ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <ListTree className="w-4 h-4" />
            <span>Topics & Chapters ({topics.length})</span>
          </button>

          <button
            onClick={() => setActiveTab("transcript")}
            className={`py-3.5 text-xs sm:text-sm font-medium border-b-2 transition-all flex items-center gap-2 whitespace-nowrap ${
              activeTab === "transcript" ? "font-semibold" : "opacity-70 hover:opacity-100"
            }`}
            style={{
              borderColor: activeTab === "transcript" ? "var(--accent)" : "transparent",
              color: activeTab === "transcript" ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <FileText className="w-4 h-4" />
            <span>Transcript</span>
          </button>
        </div>

        {/* Tab Content Body */}
        <div className="p-6 sm:p-10">
          {/* TAB 1: STRUCTURED NOTES */}
          {activeTab === "notes" && (
            <div className="space-y-8 max-w-3xl">
              {/* Executive Summary */}
              {job.summary_text && (
                <div 
                  className="p-5 rounded-xl border leading-relaxed"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-subtle)",
                  }}
                >
                  <h3 className="text-xs uppercase font-mono tracking-wider font-bold mb-2" style={{ color: "var(--accent)" }}>
                    Executive Overview
                  </h3>
                  <p className="text-sm sm:text-base leading-relaxed font-editorial italic text-lg" style={{ color: "var(--text-primary)" }}>
                    "{job.summary_text}"
                  </p>
                </div>
              )}

              {/* Definitions Box if present */}
              {definitions.length > 0 && (
                <div className="p-5 rounded-xl border"
                  style={{
                    backgroundColor: "var(--accent-subtle)",
                    borderColor: "var(--accent-border)",
                  }}
                >
                  <h3 className="text-xs uppercase font-mono tracking-wider font-bold mb-3 flex items-center gap-1.5" style={{ color: "var(--accent)" }}>
                    <Sparkles className="w-3.5 h-3.5" /> Key Terminology & Definitions
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {definitions.map((def, idx) => (
                      <div key={idx} className="p-3 rounded-lg border text-xs"
                        style={{
                          backgroundColor: "var(--bg-surface)",
                          borderColor: "var(--border-subtle)",
                        }}
                      >
                        <span className="font-bold block mb-1" style={{ color: "var(--text-primary)" }}>
                          {def.term}
                        </span>
                        <p style={{ color: "var(--text-secondary)" }}>
                          {def.definition}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Document Sections */}
              {sections.length > 0 ? (
                <div className="space-y-8">
                  {sections.map((section, idx) => (
                    <div key={idx} className="space-y-3">
                      <h2 className="font-editorial text-2xl sm:text-3xl font-medium tracking-tight border-b pb-2"
                        style={{
                          color: "var(--text-primary)",
                          borderColor: "var(--border-subtle)",
                        }}
                      >
                        {section.title}
                      </h2>
                      
                      <div className="text-sm sm:text-base leading-relaxed whitespace-pre-line"
                        style={{ color: "var(--text-secondary)" }}
                      >
                        {section.content}
                      </div>

                      {/* Subsections */}
                      {section.subsections && section.subsections.length > 0 && (
                        <div className="space-y-4 pl-4 border-l-2 mt-4"
                          style={{ borderColor: "var(--border-subtle)" }}
                        >
                          {section.subsections.map((sub, sIdx) => (
                            <div key={sIdx} className="space-y-1.5">
                              <h3 className="font-semibold text-base" style={{ color: "var(--text-primary)" }}>
                                {sub.title}
                              </h3>
                              <p className="text-sm leading-relaxed whitespace-pre-line" style={{ color: "var(--text-secondary)" }}>
                                {sub.content}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-sm leading-relaxed whitespace-pre-line" style={{ color: "var(--text-secondary)" }}>
                  {job.summary_text || "No structured sections available."}
                </div>
              )}
            </div>
          )}

          {/* TAB 2: KEY TAKEAWAYS */}
          {activeTab === "takeaways" && (
            <div className="max-w-2xl space-y-4">
              <h2 className="font-editorial text-2xl font-medium mb-4" style={{ color: "var(--text-primary)" }}>
                Essential Conclusions & Action Items
              </h2>

              {takeaways.length > 0 ? (
                <div className="space-y-3">
                  {takeaways.map((takeaway, idx) => (
                    <div 
                      key={idx}
                      className="p-4 rounded-xl border flex items-start gap-3 transition-colors"
                      style={{
                        backgroundColor: "var(--bg-canvas)",
                        borderColor: "var(--border-subtle)",
                      }}
                    >
                      <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                      <p className="text-sm sm:text-base leading-relaxed" style={{ color: "var(--text-primary)" }}>
                        {takeaway}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                  No key takeaways generated for this brief.
                </p>
              )}
            </div>
          )}

          {/* TAB 3: TOPICS & CHAPTERS */}
          {activeTab === "topics" && (
            <div className="max-w-2xl space-y-4">
              <h2 className="font-editorial text-2xl font-medium mb-4" style={{ color: "var(--text-primary)" }}>
                Core Topics Identified
              </h2>

              {topics.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {topics.map((topic, idx) => (
                    <div 
                      key={idx}
                      className="p-3.5 rounded-xl border flex items-center justify-between"
                      style={{
                        backgroundColor: "var(--bg-canvas)",
                        borderColor: "var(--border-subtle)",
                      }}
                    >
                      <span className="font-medium text-sm" style={{ color: "var(--text-primary)" }}>
                        {topic.name}
                      </span>
                      <span className="text-xs font-mono px-2 py-0.5 rounded"
                        style={{
                          backgroundColor: "var(--bg-subtle)",
                          color: "var(--text-muted)",
                        }}
                      >
                        {topic.mentioned_count} mentions
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                  No topic clusters detected.
                </p>
              )}
            </div>
          )}

          {/* TAB 4: ORIGINAL TRANSCRIPT */}
          {activeTab === "transcript" && (
            <div className="max-w-3xl space-y-4">
              <div className="flex items-center justify-between mb-2">
                <h2 className="font-editorial text-2xl font-medium" style={{ color: "var(--text-primary)" }}>
                  Transcript Segments
                </h2>
                <span className="text-xs font-mono" style={{ color: "var(--text-muted)" }}>
                  {segments.length} segments with timestamps
                </span>
              </div>

              {segments.length > 0 ? (
                <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-2">
                  {segments.map((seg, idx) => (
                    <div 
                      key={idx}
                      className="p-3 rounded-lg border text-sm flex items-start gap-3 transition-colors hover:border-gray-400"
                      style={{
                        backgroundColor: "var(--bg-canvas)",
                        borderColor: "var(--border-subtle)",
                      }}
                    >
                      <span 
                        className="font-mono text-xs px-2 py-0.5 rounded shrink-0 font-medium select-none"
                        style={{
                          backgroundColor: "var(--accent-subtle)",
                          color: "var(--accent)",
                        }}
                      >
                        {formatDuration(seg.start)}
                      </span>
                      <p className="leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                        {seg.text}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-4 rounded-xl border text-sm whitespace-pre-line"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-subtle)",
                    color: "var(--text-secondary)",
                  }}
                >
                  {job.transcript_text || "No raw transcript text available."}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
