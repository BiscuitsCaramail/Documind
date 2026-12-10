export type ChatRole = "user" | "assistant";

export interface Citation {
  chunk_id: string;
  source_number: number;
  page_number: number;
  snippet: string;
  similarity: number;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  citations: Citation[];
  model_name: string | null;
  created_at: string;
}

export interface ChatSessionSummary {
  id: string;
  document_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatSessionDetail extends ChatSessionSummary {
  messages: ChatMessage[];
}

export interface ChatAskResponse {
  session: ChatSessionSummary;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}
