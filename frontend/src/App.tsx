import { useState, useEffect, useRef, useCallback } from "react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { LandingHero } from "@/components/LandingHero";
import { Workspace } from "@/components/Workspace";
import { ProcessingView } from "@/components/ProcessingView";
import { DocumentView } from "@/components/DocumentView";
import { LibraryModal } from "@/components/LibraryModal";
import { 
  uploadFile, 
  createJob, 
  getJob, 
  listJobs, 
  retryJob, 
  deleteJob, 
  downloadFile 
} from "@/lib/api";
import { ACTIVE_JOB_STATUSES, JOB_POLL_INTERVAL } from "@/lib/constants";
import type { Job, CreateJobPayload, DownloadFormat } from "@/types";
import { Toaster, toast } from "react-hot-toast";

export function App() {
  // Theme state
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    const saved = localStorage.getItem("vidbrief_theme");
    if (saved) return saved === "dark";
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  });

  // Navigation & View State
  const [activeView, setActiveView] = useState<"workspace" | "processing" | "results">("workspace");
  const [currentJob, setCurrentJob] = useState<Job | null>(null);
  const [libraryOpen, setLibraryOpen] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [isLoadingJobs, setIsLoadingJobs] = useState(false);

  // Operation States
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isDownloading, setIsDownloading] = useState(false);
  const [isRetrying, setIsRetrying] = useState(false);

  const pollingRef = useRef<number | null>(null);

  // Sync theme
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("vidbrief_theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("vidbrief_theme", "light");
    }
  }, [darkMode]);

  // Load recent jobs on mount
  const refreshJobs = useCallback(async () => {
    try {
      setIsLoadingJobs(true);
      const res = await listJobs(0, 50);
      setJobs(res.jobs);
    } catch {
      // Offline / fallback to local storage
      const local = localStorage.getItem("vidbrief_recent_jobs");
      if (local) {
        try {
          setJobs(JSON.parse(local));
        } catch {
          // ignore
        }
      }
    } finally {
      setIsLoadingJobs(false);
    }
  }, []);

  useEffect(() => {
    refreshJobs();
  }, [refreshJobs]);

  // Save current job in localStorage as history
  const persistJobLocally = (job: Job) => {
    try {
      const local = localStorage.getItem("vidbrief_recent_jobs");
      const list: Job[] = local ? JSON.parse(local) : [];
      const updated = [job, ...list.filter((j) => j.id !== job.id)].slice(0, 30);
      localStorage.setItem("vidbrief_recent_jobs", JSON.stringify(updated));
      setJobs(updated);
    } catch {
      // ignore
    }
  };

  // Real-time polling when job is in processing state
  useEffect(() => {
    if (!currentJob) return;

    if (activeView === "processing" && ACTIVE_JOB_STATUSES.has(currentJob.status)) {
      pollingRef.current = window.setInterval(async () => {
        try {
          const fresh = await getJob(currentJob.id);
          setCurrentJob(fresh);
          persistJobLocally(fresh);

          if (fresh.status === "completed") {
            toast.success("Knowledge brief generated successfully!");
            setActiveView("results");
            refreshJobs();
            if (pollingRef.current) window.clearInterval(pollingRef.current);
          } else if (fresh.status === "failed") {
            toast.error(fresh.error_message || "Processing failed.");
            if (pollingRef.current) window.clearInterval(pollingRef.current);
          }
        } catch (err) {
          console.error("Polling error:", err);
        }
      }, JOB_POLL_INTERVAL);
    }

    return () => {
      if (pollingRef.current) window.clearInterval(pollingRef.current);
    };
  }, [currentJob, activeView, refreshJobs]);

  // Handle Form Submit
  const handleCreateJob = async (payload: CreateJobPayload, file?: File) => {
    setIsSubmitting(true);
    setUploadProgress(0);

    try {
      let finalPayload = { ...payload };

      if (file) {
        toast.loading("Uploading media file…", { id: "upload-toast" });
        const uploadRes = await uploadFile(file, (percent) => {
          setUploadProgress(percent);
        });
        toast.dismiss("upload-toast");
        finalPayload.file_path = uploadRes.file_path;
        finalPayload.original_filename = uploadRes.original_filename;
      }

      toast.loading("Enqueuing job into processing pipeline…", { id: "job-toast" });
      const job = await createJob(finalPayload);
      toast.dismiss("job-toast");
      toast.success("Job created!");

      setCurrentJob(job);
      persistJobLocally(job);
      setActiveView("processing");
    } catch (err: unknown) {
      toast.dismiss("upload-toast");
      toast.dismiss("job-toast");
      const msg = err && typeof err === "object" && "message" in err 
        ? String((err as { message: string }).message)
        : "Failed to create processing job. Please check your connection.";
      toast.error(msg);
    } finally {
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  // Handle Retry
  const handleRetry = async () => {
    if (!currentJob) return;
    setIsRetrying(true);
    try {
      const retried = await retryJob(currentJob.id);
      setCurrentJob(retried);
      persistJobLocally(retried);
      toast.success("Job re-enqueued for processing.");
    } catch (err: unknown) {
      const msg = err && typeof err === "object" && "message" in err
        ? String((err as { message: string }).message)
        : "Failed to retry job.";
      toast.error(msg);
    } finally {
      setIsRetrying(false);
    }
  };

  // Handle Delete
  const handleDeleteJob = async (id: string) => {
    try {
      await deleteJob(id);
      setJobs((prev) => prev.filter((j) => j.id !== id));
      const local = localStorage.getItem("vidbrief_recent_jobs");
      if (local) {
        const list: Job[] = JSON.parse(local);
        localStorage.setItem("vidbrief_recent_jobs", JSON.stringify(list.filter((j) => j.id !== id)));
      }
      if (currentJob?.id === id) {
        setCurrentJob(null);
        setActiveView("workspace");
      }
      toast.success("Document deleted.");
    } catch {
      toast.error("Failed to delete document.");
    }
  };

  // Handle Download File
  const handleDownload = async (format: DownloadFormat) => {
    if (!currentJob) return;
    setIsDownloading(true);
    try {
      const { blob, filename } = await downloadFile(currentJob.id, format);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename || `${currentJob.title || "brief"}.${format}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success(`Downloaded ${format.toUpperCase()}`);
    } catch {
      toast.error(`Failed to download ${format.toUpperCase()} file.`);
    } finally {
      setIsDownloading(false);
    }
  };

  // Select job from library
  const handleSelectJob = (job: Job) => {
    setCurrentJob(job);
    if (job.status === "completed") {
      setActiveView("results");
    } else {
      setActiveView("processing");
    }
  };

  return (
    <div className="min-h-screen flex flex-col transition-colors duration-200">
      <Toaster 
        toastOptions={{
          style: {
            background: darkMode ? "#1B1E26" : "#FFFFFF",
            color: darkMode ? "#F3F2EF" : "#151413",
            border: darkMode ? "1px solid #262936" : "1px solid #E6E2D8",
            fontSize: "13px",
            fontFamily: "var(--font-sans)",
          },
        }} 
      />

      {/* Navigation */}
      <Navbar
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
        onOpenLibrary={() => setLibraryOpen(true)}
        onNewBrief={() => {
          setActiveView("workspace");
          setCurrentJob(null);
        }}
        activeView={activeView}
      />

      {/* Main Content Area */}
      <main className="flex-1">
        {activeView === "workspace" && (
          <div>
            <LandingHero
              onStartClick={() => {
                const el = document.getElementById("workspace");
                el?.scrollIntoView({ behavior: "smooth" });
              }}
            />
            <Workspace
              onSubmit={handleCreateJob}
              isSubmitting={isSubmitting}
              uploadProgress={uploadProgress}
            />
          </div>
        )}

        {activeView === "processing" && currentJob && (
          <ProcessingView
            job={currentJob}
            onRetry={handleRetry}
            onCancel={() => {
              setActiveView("workspace");
            }}
            isRetrying={isRetrying}
          />
        )}

        {activeView === "results" && currentJob && (
          <DocumentView
            job={currentJob}
            onDownload={handleDownload}
            onNewBrief={() => {
              setActiveView("workspace");
              setCurrentJob(null);
            }}
            isDownloading={isDownloading}
          />
        )}
      </main>

      {/* Library Drawer / Modal */}
      <LibraryModal
        isOpen={libraryOpen}
        onClose={() => setLibraryOpen(false)}
        jobs={jobs}
        onSelectJob={handleSelectJob}
        onDeleteJob={handleDeleteJob}
        isLoading={isLoadingJobs}
      />

      {/* Footer */}
      <Footer />
    </div>
  );
}

export default App;
