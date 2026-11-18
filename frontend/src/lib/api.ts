/* ============================================================
   VidBrief — API Client
   Axios instance with interceptors and type-safe helpers
   ============================================================ */

import axios, {
  type AxiosError,
  type AxiosRequestConfig,
  type AxiosResponse,
} from "axios";
import type {
  ApiError,
  ApiResponse,
  CreateJobPayload,
  DocumentSection,
  Job,
  TranscriptSegment,
} from "@/types";

/* ─── Axios Instance ─────────────────────────────────────── */

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "/api",
  timeout: 30_000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

/* ─── Request Interceptor ────────────────────────────────── */

api.interceptors.request.use(
  (config) => {
    // Attach auth token if present
    const token = localStorage.getItem("vidbrief_token");
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

/* ─── Response Interceptor ───────────────────────────────── */

api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError<ApiError>) => {
    const apiError = normalizeError(error);

    // Global side-effects (e.g. toast) can hook here
    if (apiError.status === 401) {
      localStorage.removeItem("vidbrief_token");
      // Optionally redirect to login
    }

    return Promise.reject(apiError);
  },
);

/* ─── Error Helpers ──────────────────────────────────────── */

export function normalizeError(error: AxiosError<ApiError>): ApiError {
  if (error.response?.data) {
    return {
      success: false,
      message:
        error.response.data.message ?? "An unexpected error occurred.",
      code: error.response.data.code,
      details: error.response.data.details,
      status: error.response.status,
    };
  }

  if (error.request) {
    return {
      success: false,
      message: "Network error — please check your connection.",
      code: "NETWORK_ERROR",
      status: 0,
    };
  }

  return {
    success: false,
    message: error.message || "An unexpected error occurred.",
    code: "UNKNOWN",
    status: 0,
  };
}

export function isApiError(value: unknown): value is ApiError {
  return (
    typeof value === "object" &&
    value !== null &&
    "success" in value &&
    (value as ApiError).success === false
  );
}

/* ─── Type-safe API Functions ────────────────────────────── */

/**
 * Create a new processing job from a URL source.
 */
export async function createJob(
  payload: CreateJobPayload,
): Promise<ApiResponse<Job>> {
  const { data } = await api.post<ApiResponse<Job>>("/jobs", payload);
  return data;
}

/**
 * Upload a file and create a processing job.
 * Reports progress via `onProgress` callback (0 → 100).
 */
export async function uploadFile(
  file: File,
  options: CreateJobPayload["options"],
  onProgress?: (percent: number) => void,
): Promise<ApiResponse<Job>> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("options", JSON.stringify(options));

  const config: AxiosRequestConfig = {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 600_000, // 10 min for large uploads
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        const percent = Math.round((event.loaded / event.total) * 100);
        onProgress(percent);
      }
    },
  };

  const { data } = await api.post<ApiResponse<Job>>(
    "/jobs/upload",
    formData,
    config,
  );
  return data;
}

/**
 * Fetch a single job by ID.
 */
export async function getJob(id: string): Promise<ApiResponse<Job>> {
  const { data } = await api.get<ApiResponse<Job>>(`/jobs/${id}`);
  return data;
}

/**
 * Fetch the transcript segments for a job.
 */
export async function getJobTranscript(
  id: string,
): Promise<ApiResponse<TranscriptSegment[]>> {
  const { data } = await api.get<ApiResponse<TranscriptSegment[]>>(
    `/jobs/${id}/transcript`,
  );
  return data;
}

/**
 * Fetch the generated document sections for a job.
 */
export async function getJobDocument(
  id: string,
): Promise<ApiResponse<DocumentSection[]>> {
  const { data } = await api.get<ApiResponse<DocumentSection[]>>(
    `/jobs/${id}/document`,
  );
  return data;
}

/**
 * Download the generated output in a given format.
 * Returns a Blob for client-side download.
 */
export async function downloadFile(
  id: string,
  format: "pdf" | "md" | "docx" | "txt" = "pdf",
): Promise<Blob> {
  const { data } = await api.get(`/jobs/${id}/download`, {
    params: { format },
    responseType: "blob",
  });
  return data;
}

/**
 * Retry a failed job.
 */
export async function retryJob(id: string): Promise<ApiResponse<Job>> {
  const { data } = await api.post<ApiResponse<Job>>(`/jobs/${id}/retry`);
  return data;
}

/**
 * Delete a job and its associated files.
 */
export async function deleteJob(id: string): Promise<ApiResponse<null>> {
  const { data } = await api.delete<ApiResponse<null>>(`/jobs/${id}`);
  return data;
}

/**
 * List all jobs for the current user, newest first.
 */
export async function listJobs(): Promise<ApiResponse<Job[]>> {
  const { data } = await api.get<ApiResponse<Job[]>>("/jobs");
  return data;
}

export default api;
