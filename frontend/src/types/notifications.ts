export type NotificationType = "due_3d" | "due_1d" | "due_today";

export interface AppNotification {
  id: string;
  task_id: string;
  task_title: string;
  document_id: string | null;
  type: NotificationType;
  notify_date: string;
  title: string;
  body: string;
  due_date: string | null;
  read_at: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  items: AppNotification[];
  page: number;
  page_size: number;
  total: number;
  unread_count: number;
}

export interface UnreadCountResponse {
  unread_count: number;
}

export interface MarkAllReadResponse {
  updated: number;
}
