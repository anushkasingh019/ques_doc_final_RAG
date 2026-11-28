import axios, { AxiosError } from "axios";
import type {
  AskResponse,
  ClearHistoryResponse,
  DocumentDeleteResponse,
  DocumentListResponse,
  DocumentRecord,
  DocumentUploadResponse,
  HealthResponse,
  HistoryItem,
  HistoryListResponse,
} from "../types/api";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 90000,
});

export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<{ error?: string; detail?: string }>;
    if (!axiosErr.response) {
      if (axiosErr.code === "ECONNABORTED") {
        return "Request timed out while waiting for the backend. Please try again.";
      }
      return "Backend server is unreachable. Verify that the FastAPI server is running.";
    }
    const data = axiosErr.response.data;
    if (data?.error) {
      return data.error;
    }
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    return `Request failed with status ${axiosErr.response.status}.`;
  }
  if (err instanceof Error) {
    return err.message;
  }
  return "An unexpected error occurred.";
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/api/health", {
    timeout: 8000,
  });
  return data;
}

export async function uploadPdfDocument(
  file: File,
  onProgress?: (percent: number) => void
): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const { data } = await apiClient.post<DocumentUploadResponse>(
    "/api/documents/upload",
    formData,
    {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    }
  );
  return data;
}

export async function listDocuments(): Promise<DocumentListResponse> {
  const { data } = await apiClient.get<DocumentListResponse>("/api/documents");
  return data;
}

export async function getDocument(documentId: string): Promise<DocumentRecord> {
  const { data } = await apiClient.get<DocumentRecord>(
    `/api/documents/${encodeURIComponent(documentId)}`
  );
  return data;
}

export async function deleteDocument(
  documentId: string
): Promise<DocumentDeleteResponse> {
  const { data } = await apiClient.delete<DocumentDeleteResponse>(
    `/api/documents/${encodeURIComponent(documentId)}`
  );
  return data;
}

export async function askFreeTextQuestion(
  documentId: string,
  question: string
): Promise<AskResponse> {
  const { data } = await apiClient.post<AskResponse>("/api/ask", {
    document_id: documentId,
    question,
  });
  return data;
}

export async function askByQuestionNumber(
  documentId: string,
  questionNumber: number,
  confirmedCandidateIndex?: number
): Promise<AskResponse> {
  const { data } = await apiClient.post<AskResponse>("/api/ask-by-number", {
    document_id: documentId,
    question_number: questionNumber,
    ...(confirmedCandidateIndex !== undefined
      ? { confirmed_candidate_index: confirmedCandidateIndex }
      : {}),
  });
  return data;
}

export async function listHistory(
  documentId?: string,
  limit = 50
): Promise<HistoryListResponse> {
  const { data } = await apiClient.get<HistoryListResponse>("/api/history", {
    params: {
      ...(documentId ? { document_id: documentId } : {}),
      limit,
    },
  });
  return data;
}

export async function getHistoryItem(
  interactionId: string
): Promise<HistoryItem> {
  const { data } = await apiClient.get<HistoryItem>(
    `/api/history/${encodeURIComponent(interactionId)}`
  );
  return data;
}

export async function clearHistory(
  documentId?: string
): Promise<ClearHistoryResponse> {
  const { data } = await apiClient.delete<ClearHistoryResponse>("/api/history", {
    params: documentId ? { document_id: documentId } : undefined,
  });
  return data;
}
