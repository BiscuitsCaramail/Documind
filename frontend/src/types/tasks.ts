export type TaskPriority = "low" | "medium" | "high";
export type TaskStatus = "draft" | "pending" | "in_progress" | "done" | "cancelled";

export interface Task {
  id: string;
  document_id: string | null;
  title: string;
  description: string;
  priority: TaskPriority;
  due_date: string | null;
  status: TaskStatus;
  source_page: number | null;
  confirmed_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskList {
  items: Task[];
  page: number;
  page_size: number;
  total: number;
}

export interface TaskListParams {
  page?: number;
  pageSize?: number;
  status?: TaskStatus;
  documentId?: string;
}

export interface TaskCreatePayload {
  title: string;
  description?: string;
  priority?: TaskPriority;
  due_date?: string | null;
}

export interface TaskUpdatePayload {
  title?: string;
  description?: string;
  priority?: TaskPriority;
  due_date?: string | null;
  status?: TaskStatus;
}

export interface BulkConfirmResult {
  confirmed: number;
  skipped: number;
}

export const TASK_STATUS_LABELS: Record<TaskStatus, string> = {
  draft: "Draft",
  pending: "รอเริ่ม",
  in_progress: "กำลังทำ",
  done: "เสร็จแล้ว",
  cancelled: "ยกเลิก",
};

export const TASK_PRIORITY_LABELS: Record<TaskPriority, string> = {
  high: "สูง",
  medium: "กลาง",
  low: "ต่ำ",
};
