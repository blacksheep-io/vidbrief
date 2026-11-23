import React from "react";
import { 
  CheckCircle2, 
  CircleDot, 
  AlertCircle, 
  RotateCw, 
  ArrowLeft, 
  Clock, 
  FileText,
  Sparkles,
  Cpu,
  Layers
} from "lucide-react";
import { PROCESSING_STAGES } from "@/lib/constants";
import type { Job, JobStatus } from "@/types";

interface ProcessingViewProps {
  job: Job;
  onRetry: () => void;
  onCancel: () => void;
  isRetrying: boolean;
}

export const ProcessingView: React.FC<ProcessingViewProps> = ({
  job,
  onRetry,
  onCancel,
  isRetrying,
}) => {
  const isFailed = job.status === "failed";
  const isCompleted = job.status === "completed";

  // Ordered visible stages
  const STAGE_STEPS: { id: JobStatus; title: string; subtitle: string; icon: React.ReactNode }[] = [
    {
      id: "pending",
      title: "Validating Source",
      subtitle: "Inspecting metadata, URL, or media format…",
      icon: <Clock className="w-4 h-4" />,
    },
    {
      id: "extracting",
      title: "Extracting Transcript",
      subtitle: "Fetching captions or subtitle segments…",
      icon: <Layers className="w-4 h-4" />,
    },
    {
      id: "transcribing",
      title: "Transcribing Audio",
      subtitle: "Running faster-whisper speech recognition…",
      icon: <Cpu className="w-4 h-4" />,
    },
    {
      id: "processing",
      title: "AI Synthesis & Chunking",
      subtitle: "Hierarchical topic extraction & structuring notes…",
      icon: <Sparkles className="w-4 h-4" />,
    },
    {
      id: "generating_pdf",
      title: "Typesetting PDF Document",
      subtitle: "Embedding Bengali Unicode fonts & page formatting…",
      icon: <FileText className="w-4 h-4" />,
    },
  ];

  // Helper to determine stage status
  const getStageState = (stageId: JobStatus): "done" | "current" | "upcoming" => {
    if (isCompleted) return "done";
    if (job.status === stageId) return "current";

    const order: JobStatus[] = ["pending", "uploading", "extracting", "transcribing", "processing", "generating_pdf", "completed"];
    const currentIndex = order.indexOf(job.status);
    const targetIndex = order.indexOf(stageId);

    if (currentIndex > targetIndex) return "done";
    return "upcoming";
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10">
      <div 
        className="rounded-2xl border p-6 sm:p-8 shadow-card transition-colors duration-200"
        style={{
          backgroundColor: "var(--bg-surface)",
          borderColor: isFailed ? "var(--error)" : "var(--border-subtle)",
        }}
      >
        {/* Top Header */}
        <div className="flex items-center justify-between border-b pb-5 mb-6"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-mono uppercase tracking-wider font-semibold" style={{ color: "var(--accent)" }}>
                Job Processing
              </span>
              <span className="text-xs font-mono opacity-60">#{job.id.slice(0, 8)}</span>
            </div>
            <h2 className="font-editorial text-2xl sm:text-3xl font-medium tracking-tight" style={{ color: "var(--text-primary)" }}>
              {job.title || job.original_filename || "Processing Content…"}
            </h2>
          </div>

          <button
            onClick={onCancel}
            className="text-xs font-medium px-3 py-1.5 rounded-lg border hover:opacity-80 flex items-center gap-1.5 transition-opacity"
            style={{
              backgroundColor: "var(--bg-subtle)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Workspace</span>
          </button>
        </div>

        {/* Failed Banner */}
        {isFailed && (
          <div className="mb-6 p-4 rounded-xl border flex items-start gap-3"
            style={{
              backgroundColor: "var(--error-subtle)",
              borderColor: "var(--error)",
              color: "var(--error)",
            }}
          >
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="flex-1">
              <h3 className="font-semibold text-sm mb-1">Processing Failed</h3>
              <p className="text-xs leading-relaxed opacity-90 mb-3">
                {job.error_message || "An unexpected error occurred during transcription or synthesis."}
              </p>
              <button
                onClick={onRetry}
                disabled={isRetrying}
                className="px-4 py-2 rounded-lg font-medium text-xs flex items-center gap-2 text-white bg-red-600 hover:bg-red-700 transition-colors shadow-sm"
              >
                <RotateCw className={`w-3.5 h-3.5 ${isRetrying ? "animate-spin" : ""}`} />
                <span>Retry Processing</span>
              </button>
            </div>
          </div>
        )}

        {/* Active Stage Indicator */}
        {!isFailed && !isCompleted && (
          <div className="mb-8 p-4 rounded-xl border flex items-center justify-between"
            style={{
              backgroundColor: "var(--accent-subtle)",
              borderColor: "var(--accent-border)",
            }}
          >
            <div className="flex items-center gap-3">
              {/* Subtle animated waveform / pulse */}
              <div className="flex items-center gap-1 h-5">
                <span className="w-1 h-3 bg-indigo-600 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                <span className="w-1 h-5 bg-indigo-600 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                <span className="w-1 h-4 bg-indigo-600 rounded-full animate-bounce"></span>
                <span className="w-1 h-2 bg-indigo-600 rounded-full animate-bounce [animation-delay:-0.2s]"></span>
              </div>
              <div>
                <span className="text-xs font-mono font-semibold" style={{ color: "var(--accent)" }}>
                  Current Status
                </span>
                <p className="text-sm font-medium" style={{ color: "var(--text-primary)" }}>
                  {PROCESSING_STAGES[job.status]?.description || "Working on your brief…"}
                </p>
              </div>
            </div>

            <span className="text-xs font-mono px-2.5 py-1 rounded-full font-medium"
              style={{
                backgroundColor: "var(--bg-surface)",
                color: "var(--accent)",
                borderColor: "var(--border-subtle)",
              }}
            >
              Stage: {PROCESSING_STAGES[job.status]?.label}
            </span>
          </div>
        )}

        {/* Stages Timeline */}
        <div className="space-y-4">
          {STAGE_STEPS.map((step, idx) => {
            const state = getStageState(step.id);
            const isCurrent = state === "current";
            const isDone = state === "done";

            return (
              <div
                key={step.id}
                className={`flex items-start gap-4 p-3.5 rounded-xl border transition-all duration-300 ${
                  isCurrent ? "shadow-sm ring-1 ring-indigo-500/30" : ""
                }`}
                style={{
                  backgroundColor: isCurrent 
                    ? "var(--accent-subtle)" 
                    : isDone 
                    ? "var(--bg-subtle)" 
                    : "var(--bg-canvas)",
                  borderColor: isCurrent 
                    ? "var(--accent)" 
                    : isDone 
                    ? "var(--border-subtle)" 
                    : "var(--border-subtle)",
                  opacity: state === "upcoming" ? 0.6 : 1,
                }}
              >
                {/* Status Icon */}
                <div className="shrink-0 mt-0.5">
                  {isDone ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                  ) : isCurrent ? (
                    <div className="w-5 h-5 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin" />
                  ) : (
                    <CircleDot className="w-5 h-5 text-gray-400" />
                  )}
                </div>

                {/* Details */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <h4 className="font-semibold text-sm" style={{ color: "var(--text-primary)" }}>
                      {step.title}
                    </h4>
                    <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                      Step {idx + 1} of {STAGE_STEPS.length}
                    </span>
                  </div>
                  <p className="text-xs mt-0.5" style={{ color: "var(--text-secondary)" }}>
                    {step.subtitle}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Job Meta Footer */}
        <div className="mt-8 pt-5 border-t flex flex-wrap items-center justify-between text-xs gap-3"
          style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
        >
          <div>
            <span>Reading Depth: </span>
            <span className="font-mono font-medium capitalize" style={{ color: "var(--text-primary)" }}>
              {job.reading_depth.replace("_", " ")}
            </span>
          </div>

          <div>
            <span>Source: </span>
            <span className="font-mono font-medium uppercase" style={{ color: "var(--text-primary)" }}>
              {job.source_type}
            </span>
          </div>

          <div>
            <span>Auto-refreshing status every ~2.5s</span>
          </div>
        </div>
      </div>
    </div>
  );
};
