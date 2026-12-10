import type {
  AppNotification,
  MarkAllReadResponse,
  NotificationListResponse,
  UnreadCountResponse,
} from "../types/notifications";
import { apiRequest } from "./api";

export async function listNotifications(
  params: { page: number; pageSize: number; unreadOnly?: boolean },
  signal?: AbortSignal,
): Promise<NotificationListResponse> {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  if (params.unreadOnly) query.set("unread_only", "true");
  return apiRequest<NotificationListResponse>(`/notifications?${query.toString()}`, {
    signal,
  });
}

export async function getUnreadCount(signal?: AbortSignal): Promise<UnreadCountResponse> {
  return apiRequest<UnreadCountResponse>("/notifications/unread-count", { signal });
}

export async function markNotificationRead(id: string): Promise<AppNotification> {
  return apiRequest<AppNotification>(`/notifications/${id}/read`, { method: "POST" });
}

export async function markAllNotificationsRead(): Promise<MarkAllReadResponse> {
  return apiRequest<MarkAllReadResponse>("/notifications/read-all", { method: "POST" });
}
