/* ============================================================
   VidBrief — API Client
   Type-safe helpers over the real backend contract. The backend returns
   raw JSON objects (no envelope), so these functions return data directly.
   ============================================================ */

import axios, { type AxiosError, type AxiosRequestConfig } from "axios";
import type {
  ApiError,
  CreateJobPayload,
  DocumentResponse,
  DownloadFormat,
  Job,
  JobListResponse,
  TranscriptResponse,
  UploadResponse,
} from "@/types";

/* ─── Axios Instance ─────────────────────────────────────── */

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "/api",
  timeout: 30_000,
  headers: {
    Accept: "application/json",
  },
});

/* ─── Error Normalization ────────────────────────────────── */

export function normalizeError(error: AxiosError | Error): ApiError {
  if (axios.isAxiosError(error)) {
    if (error.response) {
      const data = error.response.data as { detail?: unknown } | undefined;
      const detail = data?.detail;
      let message = "An unexpected error occurred.";
      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail) && detail.length > 0) {
        // FastAPI validation errors: [{ loc, msg, type }]
        const first = detail[0] as { msg?: string };
        if (first?.msg) message = first.msg;
      }
      return {
        message,
        status: error.response.status,
        details: detail,
      };
    }
    if (error.request) {
      return {
        message:
          "Cannot reach the VidBrief server. Is the backend running on :8000?",
        code: "NETWORK_ERROR",
        status: 0,
      };
    }
  }
  return {
    message: error.message || "An unexpected error occurred.",
    code: "UNKNOWN",
    status: 0,
  };
}

export function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "status" in value;
}

/* ─── Job endpoints ──────────────────────────────────────── */

/** POST /uploads — upload an audio/video file (reports progress 0→100). */
export async function uploadFile(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const config: AxiosRequestConfig = {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 900_000, // 15 min for large uploads
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    },
  };

  const { data } = await api.post<UploadResponse>("/uploads", formData, config);
  return data;
}

/** POST /jobs — create a processing job from a URL or an uploaded file. */
export async function createJob(payload: CreateJobPayload): Promise<Job> {
  const { data } = await api.post<Job>("/jobs", payload);
  return data;
}

/** GET /jobs — list jobs, most recent first. */
export async function listJobs(
  skip = 0,
  limit = 50,
  status?: string,
): Promise<JobListResponse> {
  const { data } = await api.get<JobListResponse>("/jobs", {
    params: { skip, limit, ...(status ? { status } : {}) },
  });
  return data;
}

/** GET /jobs/{id} — full job details. */
export async function getJob(id: string): Promise<Job> {
  const { data } = await api.get<Job>(`/jobs/${id}`);
  return data;
}

/** POST /jobs/{id}/retry — re-enqueue a failed job. */
export async function retryJob(id: string): Promise<Job> {
  const { data } = await api.post<Job>(`/jobs/${id}/retry`);
  return data;
}

/** DELETE /jobs/{id} — delete the job and its files (204). */
export async function deleteJob(id: string): Promise<void> {
  await api.delete(`/jobs/${id}`);
}

/* ─── Content endpoints ──────────────────────────────────── */

/** GET /jobs/{id}/transcript — transcript text + segments. */
export async function getTranscript(id: string): Promise<TranscriptResponse> {
  const { data } = await api.get<TranscriptResponse>(`/jobs/${id}/transcript`);
  return data;
}

/** GET /jobs/{id}/document — generated summary document. */
export async function getDocument(id: string): Promise<DocumentResponse> {
  const { data } = await api.get<DocumentResponse>(`/jobs/${id}/document`);
  return data;
}

/** GET /jobs/{id}/download/{format} — download a generated file as a Blob. */
export async function downloadFile(
  id: string,
  format: DownloadFormat,
): Promise<{ blob: Blob; filename: string }> {
  const { data, headers } = await api.get<Blob>(`/jobs/${id}/download/${format}`, {
    responseType: "blob",
    timeout: 120_000,
  });
  const filename = parseDownloadFilename(headers, format);
  return { blob: data, filename };
}

/* ─── Helpers ────────────────────────────────────────────── */

function parseDownloadFilename(
  headers: Record<string, unknown>,
  format: DownloadFormat,
): string {
  const disposition = headers["content-disposition"] as string | undefined;
  if (disposition) {
    const utfMatch = /filename\*=UTF-8''([^;]+)/i.exec(disposition);
    if (utfMatch) return decodeURIComponent(utfMatch[1]);
    const plainMatch = /filename="?([^";]+)"?/i.exec(disposition);
    if (plainMatch) return plainMatch[1];
  }
  return `vidbrief-output.${format}`;
}

/** Trigger a client-side download of a Blob. */
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export default api;
