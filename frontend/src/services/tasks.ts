import type {
  BulkConfirmResult,
  Task,
  TaskCreatePayload,
  TaskList,
  TaskListParams,
  TaskUpdatePayload,
} from "../types/tasks";
import { apiRequest } from "./api";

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

export async function listTasks(
  params: TaskListParams = {},
  signal?: AbortSignal,
): Promise<TaskList> {
  return apiRequest<TaskList>(
    `/tasks${toQuery({
      page: params.page,
      page_size: params.pageSize,
      status: params.status,
      document_id: params.documentId,
    })}`,
    { signal },
  );
}

export async function createTask(payload: TaskCreatePayload): Promise<Task> {
  return apiRequest<Task>("/tasks", { method: "POST", body: payload });
}

export async function updateTask(
  taskId: string,
  payload: TaskUpdatePayload,
): Promise<Task> {
  return apiRequest<Task>(`/tasks/${taskId}`, { method: "PATCH", body: payload });
}

export async function deleteTask(taskId: string): Promise<void> {
  await apiRequest<void>(`/tasks/${taskId}`, { method: "DELETE" });
}

export async function confirmTask(taskId: string): Promise<Task> {
  return apiRequest<Task>(`/tasks/${taskId}/confirm`, { method: "POST" });
}

export async function confirmTasks(taskIds: string[]): Promise<BulkConfirmResult> {
  return apiRequest<BulkConfirmResult>("/tasks/confirm-bulk", {
    method: "POST",
    body: { task_ids: taskIds },
  });
}
