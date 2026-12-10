import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CornerDownLeft,
  Loader2,
  MessageSquarePlus,
  Quote,
  Send,
  Trash2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { ApiError } from "../services/api";
import {
  askChatSession,
  createChatSession,
  deleteChatSession,
  getChatSession,
  listChatSessions,
} from "../services/chat";
import type { ChatSessionDetail } from "../types/chat";

interface ChatPanelProps {
  documentId: string;
  onCitationClick: (page: number) => void;
}

const MAX_MESSAGE_CHARS = 2000;

export function ChatPanel({ documentId, onCitationClick }: ChatPanelProps) {
  const queryClient = useQueryClient();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const threadRef = useRef<HTMLDivElement>(null);

  const sessionsQuery = useQuery({
    queryKey: ["chat-sessions", documentId],
    queryFn: ({ signal }) => listChatSessions(documentId, signal),
  });

  const sessions = sessionsQuery.data ?? [];

  useEffect(() => {
    if (sessionsQuery.isLoading) return;
    const available = sessionsQuery.data ?? [];
    setActiveSessionId((current) =>
      current && available.some((session) => session.id === current)
        ? current
        : (available[0]?.id ?? null),
    );
  }, [sessionsQuery.data, sessionsQuery.isLoading]);

  const sessionQuery = useQuery({
    queryKey: ["chat-session", activeSessionId],
    queryFn: ({ signal }) => getChatSession(activeSessionId as string, signal),
    enabled: Boolean(activeSessionId),
  });

  const messages = sessionQuery.data?.messages ?? [];

  const createMutation = useMutation({
    mutationFn: () => createChatSession(documentId),
    onSuccess: (session) => {
      setError(null);
      setActiveSessionId(session.id);
      void queryClient.invalidateQueries({ queryKey: ["chat-sessions", documentId] });
    },
    onError: (caught) => {
      setError(caught instanceof ApiError ? caught.message : "เริ่มแชทใหม่ไม่สำเร็จ");
    },
  });

  const sendMutation = useMutation({
    mutationFn: async (content: string) => {
      let sessionId = activeSessionId;
      if (!sessionId) {
        const created = await createChatSession(documentId);
        sessionId = created.id;
        setActiveSessionId(created.id);
      }
      const response = await askChatSession(sessionId, content);
      return { sessionId, response };
    },
    onSuccess: ({ sessionId, response }) => {
      setError(null);
      queryClient.setQueryData<ChatSessionDetail | undefined>(
        ["chat-session", sessionId],
        (previous) => ({
          ...(previous ?? response.session),
          ...response.session,
          messages: [
            ...(previous?.messages ?? []),
            response.user_message,
            response.assistant_message,
          ],
        }),
      );
      void queryClient.invalidateQueries({ queryKey: ["chat-sessions", documentId] });
    },
    onError: (caught, content) => {
      setDraft(content);
      setError(
        caught instanceof ApiError ? caught.message : "ส่งคำถามไม่สำเร็จ กรุณาลองใหม่",
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (sessionId: string) => deleteChatSession(sessionId),
    onSuccess: (_result, sessionId) => {
      queryClient.removeQueries({ queryKey: ["chat-session", sessionId] });
      setActiveSessionId((current) => (current === sessionId ? null : current));
      void queryClient.invalidateQueries({ queryKey: ["chat-sessions", documentId] });
    },
    onError: (caught) => {
      setError(caught instanceof ApiError ? caught.message : "ลบแชทไม่สำเร็จ");
    },
  });

  useEffect(() => {
    const element = threadRef.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [messages.length, sendMutation.isPending, activeSessionId]);

  const isBusy = sendMutation.isPending || createMutation.isPending;
  const trimmed = draft.trim();
  const canSend = trimmed.length > 0 && !isBusy && !sessionQuery.isLoading;

  const handleSubmit = () => {
    if (!canSend) return;
    setDraft("");
    setError(null);
    sendMutation.mutate(trimmed);
  };

  return (
    <section className="mt-5 overflow-hidden rounded-2xl border border-line bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line/70 px-4 py-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
            Ask this document
          </p>
          <h2 className="mt-1 text-[14px] font-semibold tracking-tight">
            ถาม-ตอบจากเนื้อหาในเอกสาร
          </h2>
        </div>
        <button
          type="button"
          onClick={() => createMutation.mutate()}
          disabled={isBusy}
          className="inline-flex h-8 items-center gap-1.5 rounded-full border border-line bg-white px-3 text-[11px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
        >
          {createMutation.isPending ? (
            <Loader2 size={12} className="animate-spin" aria-hidden="true" />
          ) : (
            <MessageSquarePlus size={13} aria-hidden="true" />
          )}
          แชทใหม่
        </button>
      </div>

      <div className="grid gap-0 md:grid-cols-[224px_1fr]">
        <aside className="border-b border-line/70 md:border-b-0 md:border-r">
          <p className="px-4 py-2 font-mono text-[9px] uppercase tracking-[0.16em] text-muted">
            Sessions · {sessions.length}
          </p>

          {sessionsQuery.isLoading && (
            <div className="space-y-2 px-3 pb-3">
              {[0, 1].map((index) => (
                <div key={index} className="h-12 animate-pulse rounded-xl bg-paper-deep/60" />
              ))}
            </div>
          )}

          {!sessionsQuery.isLoading && sessions.length === 0 && (
            <p className="px-4 pb-4 text-[11px] leading-5 text-muted">
              ยังไม่มีแชท เริ่มถามคำถามแรกได้เลย
            </p>
          )}

          <ul className="max-h-52 space-y-1 overflow-y-auto px-2 pb-3 md:max-h-[360px]">
            {sessions.map((session) => {
              const active = session.id === activeSessionId;
              return (
                <li key={session.id}>
                  <div
                    className={`group flex items-center gap-1 rounded-xl border px-2 py-1.5 transition-colors ${
                      active
                        ? "border-moss/25 bg-lime/20"
                        : "border-transparent hover:border-line hover:bg-paper-deep/40"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveSessionId(session.id);
                        setError(null);
                      }}
                      className="min-w-0 flex-1 text-left"
                    >
                      <span className="block truncate text-[12px] font-medium text-ink">
                        {session.title}
                      </span>
                      <span className="mt-0.5 block font-mono text-[9px] uppercase tracking-[0.12em] text-muted">
                        {session.message_count} msg
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(session.id)}
                      disabled={deleteMutation.isPending}
                      aria-label={`ลบแชท ${session.title}`}
                      className="grid size-7 shrink-0 place-items-center rounded-full text-muted opacity-0 transition-all hover:bg-danger/10 hover:text-danger focus-visible:opacity-100 group-hover:opacity-100 disabled:opacity-40"
                    >
                      <Trash2 size={12} aria-hidden="true" />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        </aside>

        <div className="flex min-h-[360px] min-w-0 flex-col">
          <div ref={threadRef} className="flex-1 space-y-4 overflow-y-auto px-4 py-4 md:max-h-[420px]">
            {sessionQuery.isLoading && (
              <div className="space-y-3">
                <div className="h-14 w-2/3 animate-pulse rounded-2xl bg-paper-deep/60" />
                <div className="ml-auto h-14 w-1/2 animate-pulse rounded-2xl bg-paper-deep/60" />
              </div>
            )}

            {sessionQuery.isError && (
              <p className="text-[12px] text-danger">
                {sessionQuery.error instanceof ApiError
                  ? sessionQuery.error.message
                  : "โหลดแชทไม่สำเร็จ"}
              </p>
            )}

            {!sessionQuery.isLoading &&
              !sessionQuery.isError &&
              messages.length === 0 &&
              !sendMutation.isPending && (
                <div className="rounded-xl border border-dashed border-line-strong/70 bg-paper-deep/20 px-4 py-6 text-center">
                  <p className="text-[12px] font-medium text-ink">ถามอะไรเกี่ยวกับเอกสารนี้ก็ได้</p>
                  <p className="mx-auto mt-1.5 max-w-sm text-[11px] leading-6 text-muted">
                    คำตอบจะอ้างอิงเฉพาะเนื้อหาในเอกสารนี้เท่านั้น
                    พร้อมเลขหน้าอ้างอิงที่กดดูใน PDF ได้
                  </p>
                </div>
              )}

            {messages.map((message) => {
              const isUser = message.role === "user";
              return (
                <div key={message.id} className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-[85%] ${isUser ? "" : "min-w-0"}`}>
                    <div
                      className={`whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-[13px] leading-7 ${
                        isUser
                          ? "rounded-br-md bg-ink text-white"
                          : "rounded-bl-md border border-line bg-paper-deep/40 text-ink/90"
                      }`}
                    >
                      {message.content}
                    </div>

                    {!isUser && message.citations.length > 0 && (
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        {message.citations.map((citation) => (
                          <button
                            key={`${message.id}-${citation.chunk_id}`}
                            type="button"
                            onClick={() => onCitationClick(citation.page_number)}
                            title={citation.snippet}
                            className="inline-flex items-center gap-1 rounded-full border border-moss/20 bg-lime/25 px-2 py-0.5 text-[10px] font-medium text-moss transition-colors hover:bg-lime/50"
                          >
                            <Quote size={10} aria-hidden="true" />
                            หน้า {citation.page_number}
                            <span className="font-mono text-[9px] text-moss/70">
                              {Math.round(citation.similarity * 100)}%
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}

            {sendMutation.isPending && (
              <div className="flex justify-start">
                <div className="inline-flex items-center gap-2 rounded-2xl rounded-bl-md border border-line bg-paper-deep/40 px-3.5 py-2.5 text-[12px] text-muted">
                  <Loader2 size={13} className="animate-spin" aria-hidden="true" />
                  กำลังค้นหาในเอกสารและเรียบเรียงคำตอบ…
                </div>
              </div>
            )}
          </div>

          {error && (
            <p className="mx-4 mb-2 rounded-xl border border-danger/20 bg-danger/5 px-3 py-2 text-[11px] leading-5 text-danger">
              {error}
            </p>
          )}

          <div className="border-t border-line/70 px-3 py-3">
            <div className="rounded-xl border border-line bg-white focus-within:border-line-strong">
              <textarea
                value={draft}
                onChange={(event) => setDraft(event.target.value.slice(0, MAX_MESSAGE_CHARS))}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    handleSubmit();
                  }
                }}
                rows={2}
                placeholder="พิมพ์คำถามเกี่ยวกับเอกสารนี้… (Enter เพื่อส่ง, Shift+Enter ขึ้นบรรทัดใหม่)"
                aria-label="คำถามสำหรับเอกสารนี้"
                className="w-full resize-none bg-transparent px-3 py-2.5 text-[13px] leading-6 text-ink outline-none placeholder:text-muted/70"
              />
              <div className="flex items-center justify-between gap-2 px-3 pb-2">
                <span
                  className={`font-mono text-[9px] tabular-nums ${
                    draft.length > MAX_MESSAGE_CHARS - 200 ? "text-warn" : "text-muted/70"
                  }`}
                >
                  {draft.length}/{MAX_MESSAGE_CHARS}
                </span>
                <button
                  type="button"
                  onClick={handleSubmit}
                  disabled={!canSend}
                  className="inline-flex h-8 items-center gap-1.5 rounded-full bg-ink px-3.5 text-[11px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-40"
                >
                  {sendMutation.isPending ? (
                    <Loader2 size={13} className="animate-spin" aria-hidden="true" />
                  ) : (
                    <Send size={13} aria-hidden="true" />
                  )}
                  ส่ง
                </button>
              </div>
            </div>
            <p className="mt-1.5 flex items-center gap-1 text-[10px] text-muted/80">
              <CornerDownLeft size={10} aria-hidden="true" />
              AI ตอบจากเอกสารนี้เท่านั้น หากไม่พบข้อมูลจะแจ้งว่าไม่พบ ไม่เดาคำตอบ
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
