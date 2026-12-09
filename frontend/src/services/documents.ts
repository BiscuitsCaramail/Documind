import type {
  DocumentItem,
  DocumentList,
  DocumentListParams,
  DocumentStatusItem,
  DocumentUploadResult,
  Summary,
} from "../types/documents";
import type { Task } from "../types/tasks";
import { apiRequest, apiRequestBlob, uploadWithProgress } from "./api";

function toQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "" && value !== "all") {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

export async function listDocuments(
  params: DocumentListParams = {},
  signal?: AbortSignal,
): Promise<DocumentList> {
  return apiRequest<DocumentList>(
    `/documents${toQuery({
      page: params.page,
      page_size: params.pageSize,
      status: params.status,
    })}`,
    { signal },
  );
}

export async function getDocument(
  documentId: string,
  signal?: AbortSignal,
): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(`/documents/${documentId}`, { signal });
}

export async function getDocumentStatus(
  documentId: string,
  signal?: AbortSignal,
): Promise<DocumentStatusItem> {
  return apiRequest<DocumentStatusItem>(`/documents/${documentId}/status`, { signal });
}

export async function getDocumentSummary(
  documentId: string,
  signal?: AbortSignal,
): Promise<Summary> {
  return apiRequest<Summary>(`/documents/${documentId}/summary`, { signal });
}

export async function getDocumentTasks(
  documentId: string,
  signal?: AbortSignal,
): Promise<Task[]> {
  return apiRequest<Task[]>(`/documents/${documentId}/tasks`, { signal });
}

export async function uploadDocument(
  file: File,
  onProgress: (percent: number) => void,
  signal?: AbortSignal,
): Promise<DocumentUploadResult> {
  const form = new FormData();
  form.append("file", file);
  return uploadWithProgress<DocumentUploadResult>("/documents", form, onProgress, {
    signal,
  });
}

export async function reprocessDocument(documentId: string): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(`/documents/${documentId}/reprocess`, { method: "POST" });
}

export async function deleteDocument(documentId: string): Promise<void> {
  await apiRequest<void>(`/documents/${documentId}`, { method: "DELETE" });
}

export async function fetchDocumentFile(
  documentId: string,
  signal?: AbortSignal,
): Promise<Blob> {
  return apiRequestBlob(`/documents/${documentId}/file`, signal);
}
