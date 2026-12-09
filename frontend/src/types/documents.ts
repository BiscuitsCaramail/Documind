export type DocumentStatus = "queued" | "processing" | "completed" | "failed";

export interface DocumentItem {
  id: string;
  filename: string;
  status: DocumentStatus;
  page_count: number | null;
  file_size: number;
  mime_type: string;
  error_code: string | null;
  error_message: string | null;
  attempt_count: number;
  processing_started_at: string | null;
  processed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentStatusItem {
  id: string;
  status: DocumentStatus;
  error_code: string | null;
  error_message: string | null;
  attempt_count: number;
  processing_started_at: string | null;
  processed_at: string | null;
}

export interface DocumentList {
  items: DocumentItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface DocumentUploadResult {
  document_id: string;
  filename: string;
  status: DocumentStatus;
  page_count: number | null;
}

export interface Summary {
  document_id: string;
  summary: string;
  key_points: string[];
  model_name: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentListParams {
  page?: number;
  pageSize?: number;
  status?: DocumentStatus;
}
