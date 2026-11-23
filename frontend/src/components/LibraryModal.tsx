import React, { useState } from "react";
import { 
  X, 
  FolderArchive, 
  Search, 
  Trash2, 
  ArrowRight, 
  FileText
} from "lucide-react";
import { formatDuration, formatDate } from "@/lib/utils";
import type { Job } from "@/types";

interface LibraryModalProps {
  isOpen: boolean;
  onClose: () => void;
  jobs: Job[];
  onSelectJob: (job: Job) => void;
  onDeleteJob: (id: string) => Promise<void>;
  isLoading: boolean;
}

export const LibraryModal: React.FC<LibraryModalProps> = ({
  isOpen,
  onClose,
  jobs,
  onSelectJob,
  onDeleteJob,
  isLoading,
}) => {
  const [searchQuery, setSearchQuery] = useState("");

  if (!isOpen) return null;

  const filteredJobs = jobs.filter((job) => {
    const title = (job.title || job.original_filename || "").toLowerCase();
    const query = searchQuery.toLowerCase();
    return title.includes(query) || job.reading_depth.includes(query) || (job.detected_language || "").includes(query);
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fadeIn">
      <div 
        className="w-full max-w-2xl max-h-[85vh] rounded-2xl border shadow-xl flex flex-col overflow-hidden"
        style={{
          backgroundColor: "var(--bg-surface)",
          borderColor: "var(--border-subtle)",
        }}
      >
        {/* Header */}
        <div className="p-5 border-b flex items-center justify-between"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <div className="flex items-center gap-2">
            <div 
              className="w-8 h-8 rounded-lg flex items-center justify-center"
              style={{
                backgroundColor: "var(--accent-subtle)",
                color: "var(--accent)",
              }}
            >
              <FolderArchive className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-editorial text-xl font-medium" style={{ color: "var(--text-primary)" }}>
                Document Library
              </h3>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Your processed briefs and notes history ({jobs.length})
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg border hover:opacity-80 transition-opacity"
            style={{
              backgroundColor: "var(--bg-subtle)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Search */}
        <div className="p-4 border-b" style={{ borderColor: "var(--border-subtle)" }}>
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search by title, depth, or language…"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 rounded-lg border text-xs sm:text-sm outline-none"
              style={{
                backgroundColor: "var(--bg-canvas)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-primary)",
              }}
            />
          </div>
        </div>

        {/* List Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-2.5">
          {isLoading ? (
            <div className="p-8 text-center text-xs" style={{ color: "var(--text-muted)" }}>
              <div className="w-5 h-5 border-2 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
              Loading your library…
            </div>
          ) : filteredJobs.length === 0 ? (
            <div className="p-12 text-center text-xs" style={{ color: "var(--text-muted)" }}>
              <FileText className="w-8 h-8 mx-auto mb-2 opacity-40" />
              <p className="font-medium text-sm mb-1" style={{ color: "var(--text-primary)" }}>
                No documents found
              </p>
              <p>Process a YouTube video or uploaded file to see your knowledge documents here.</p>
            </div>
          ) : (
            filteredJobs.map((job) => (
              <div
                key={job.id}
                className="p-3.5 rounded-xl border flex items-center justify-between gap-3 transition-colors hover:border-gray-400 group"
                style={{
                  backgroundColor: "var(--bg-canvas)",
                  borderColor: "var(--border-subtle)",
                }}
              >
                {/* Info */}
                <div 
                  className="flex-1 min-w-0 cursor-pointer"
                  onClick={() => {
                    onSelectJob(job);
                    onClose();
                  }}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span 
                      className={`w-2 h-2 rounded-full ${
                        job.status === "completed" ? "bg-emerald-500" : job.status === "failed" ? "bg-red-500" : "bg-amber-500 animate-pulse"
                      }`}
                    />
                    <span className="text-[10px] font-mono uppercase tracking-wider font-semibold" style={{ color: "var(--accent)" }}>
                      {job.reading_depth.replace("_", " ")}
                    </span>
                    {job.duration_seconds && job.duration_seconds > 0 && (
                      <span className="text-[10px] font-mono opacity-60">
                        • {formatDuration(job.duration_seconds)}
                      </span>
                    )}
                    {job.created_at && (
                      <span className="text-[10px] font-mono opacity-60">
                        • {formatDate(job.created_at)}
                      </span>
                    )}
                  </div>

                  <h4 className="font-medium text-sm truncate" style={{ color: "var(--text-primary)" }}>
                    {job.title || job.original_filename || "Untitled Brief"}
                  </h4>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => {
                      onSelectJob(job);
                      onClose();
                    }}
                    className="p-1.5 rounded-lg border text-xs font-medium flex items-center gap-1 hover:opacity-80 transition-opacity"
                    style={{
                      backgroundColor: "var(--bg-surface)",
                      borderColor: "var(--border-subtle)",
                      color: "var(--text-secondary)",
                    }}
                  >
                    <span>View</span>
                    <ArrowRight className="w-3 h-3" />
                  </button>

                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteJob(job.id);
                    }}
                    className="p-1.5 rounded-lg border hover:text-red-500 transition-colors opacity-60 hover:opacity-100"
                    style={{
                      backgroundColor: "var(--bg-surface)",
                      borderColor: "var(--border-subtle)",
                    }}
                    title="Delete document"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
