import type {
  ChatAskResponse,
  ChatSessionDetail,
  ChatSessionSummary,
} from "../types/chat";
import { apiRequest } from "./api";

export async function listChatSessions(
  documentId: string,
  signal?: AbortSignal,
): Promise<ChatSessionSummary[]> {
  return apiRequest<ChatSessionSummary[]>(
    `/chat/sessions?document_id=${encodeURIComponent(documentId)}`,
    { signal },
  );
}

export async function createChatSession(
  documentId: string,
  title?: string,
): Promise<ChatSessionSummary> {
  return apiRequest<ChatSessionSummary>("/chat/sessions", {
    method: "POST",
    body: title ? { document_id: documentId, title } : { document_id: documentId },
  });
}

export async function getChatSession(
  sessionId: string,
  signal?: AbortSignal,
): Promise<ChatSessionDetail> {
  return apiRequest<ChatSessionDetail>(`/chat/sessions/${sessionId}`, { signal });
}

export async function deleteChatSession(sessionId: string): Promise<void> {
  await apiRequest<void>(`/chat/sessions/${sessionId}`, { method: "DELETE" });
}

export async function askChatSession(
  sessionId: string,
  content: string,
): Promise<ChatAskResponse> {
  return apiRequest<ChatAskResponse>(`/chat/sessions/${sessionId}/messages`, {
    method: "POST",
    body: { content },
  });
}
