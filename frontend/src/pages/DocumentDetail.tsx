import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Check,
  CheckCheck,
  Download,
  ExternalLink,
  FileWarning,
  Loader2,
  RefreshCw,
  Sparkles,
  Trash2,
} from "lucide-react";
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { ConfirmDialog } from "../components/ConfirmDialog";
import { ChatPanel } from "../components/ChatPanel";
import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { DocumentStatusPill, PriorityLabel, TaskStatusPill } from "../components/StatusBadge";
import { formatDate, formatDateTime, formatFileSize, isOverdue } from "../lib/format";
import { translateErrorCode } from "../lib/errors";
import { ApiError } from "../services/api";
import {
  deleteDocument,
  fetchDocumentFile,
  getDocument,
  getDocumentStatus,
  getDocumentSummary,
  getDocumentTasks,
  reprocessDocument,
} from "../services/documents";
import { confirmTask, confirmTasks } from "../services/tasks";
import type { Task } from "../types/tasks";

const PdfViewer = lazy(() =>
  import("../components/PdfViewer").then((module) => ({ default: module.PdfViewer })),
);

export function DocumentDetail() {
  const { documentId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [pdfPage, setPdfPage] = useState<number | undefined>(undefined);
  const settledStatusRef = useRef<string | null>(null);
  const pdfSectionRef = useRef<HTMLElement>(null);

  const documentQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: ({ signal }) => getDocument(documentId, signal),
    enabled: Boolean(documentId),
  });

  const document = documentQuery.data;

  const statusQuery = useQuery({
    queryKey: ["document-status", documentId],
    queryFn: ({ signal }) => getDocumentStatus(documentId, signal),
    enabled: Boolean(documentId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "queued" || status === "processing" ? 3000 : false;
    },
  });

  const status = statusQuery.data?.status ?? document?.status ?? "queued";
  const isProcessing = status === "queued" || status === "processing";
  const isFailed = status === "failed";
  const isCompleted = status === "completed";

  useEffect(() => {
    const current = statusQuery.data?.status;
    if (!current) return;
    if (current !== "completed" && current !== "failed") {
      settledStatusRef.current = null;
      return;
    }
    if (settledStatusRef.current === current) return;
    settledStatusRef.current = current;

    void queryClient.invalidateQueries({ queryKey: ["document", documentId] });
    void queryClient.invalidateQueries({ queryKey: ["document-summary", documentId] });
    void queryClient.invalidateQueries({ queryKey: ["document-tasks", documentId] });
    void queryClient.invalidateQueries({ queryKey: ["documents"] });
    void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  }, [statusQuery.data, documentId, queryClient]);

  const summaryQuery = useQuery({
    queryKey: ["document-summary", documentId],
    queryFn: ({ signal }) => getDocumentSummary(documentId, signal),
    enabled: isCompleted,
    retry: false,
  });

  const tasksQuery = useQuery({
    queryKey: ["document-tasks", documentId],
    queryFn: ({ signal }) => getDocumentTasks(documentId, signal),
    enabled: isCompleted || isFailed,
  });

  const fileQuery = useQuery({
    queryKey: ["document-file", documentId],
    queryFn: ({ signal }) => fetchDocumentFile(documentId, signal),
    enabled: Boolean(documentId),
    staleTime: Number.POSITIVE_INFINITY,
    gcTime: 5 * 60_000,
  });

  useEffect(() => {
    if (!fileQuery.data) {
      setPdfUrl(null);
      return;
    }
    const url = URL.createObjectURL(fileQuery.data);
    setPdfUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [fileQuery.data]);

  const tasks = useMemo(() => tasksQuery.data ?? [], [tasksQuery.data]);
  const drafts = useMemo(() => tasks.filter((task) => task.status === "draft"), [tasks]);
  const confirmed = useMemo(() => tasks.filter((task) => task.status !== "draft"), [tasks]);

  useEffect(() => {
    setSelected((current) => {
      const valid = new Set(drafts.map((task) => task.id));
      const next = new Set([...current].filter((id) => valid.has(id)));
      return next.size === current.size ? current : next;
    });
  }, [drafts]);

  const refreshAll = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["document", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["document-status", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["document-summary", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["document-tasks", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["documents"] }),
      queryClient.invalidateQueries({ queryKey: ["tasks"] }),
      queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
    ]);
  };

  const reprocessMutation = useMutation({
    mutationFn: () => reprocessDocument(documentId),
    onSuccess: async () => {
      setActionError(null);
      setSelected(new Set());
      await refreshAll();
    },
    onError: (error) => {
      setActionError(
        error instanceof ApiError ? error.message : "สั่งประมวลผลใหม่ไม่สำเร็จ",
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteDocument(documentId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      await queryClient.invalidateQueries({ queryKey: ["tasks"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      navigate("/documents", { replace: true });
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ลบเอกสารไม่สำเร็จ");
    },
  });

  const confirmOneMutation = useMutation({
    mutationFn: (taskId: string) => confirmTask(taskId),
    onSuccess: async () => {
      setActionError(null);
      await refreshAll();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ยืนยันงานไม่สำเร็จ");
    },
  });

  const confirmBulkMutation = useMutation({
    mutationFn: (taskIds: string[]) => confirmTasks(taskIds),
    onSuccess: async () => {
      setActionError(null);
      setSelected(new Set());
      await refreshAll();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ยืนยันงานไม่สำเร็จ");
    },
  });

  const toggleSelected = (taskId: string) => {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(taskId)) next.delete(taskId);
      else next.add(taskId);
      return next;
    });
  };

  if (documentQuery.isLoading) {
    return (
      <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
        <div className="h-6 w-40 animate-pulse rounded bg-paper-deep" />
        <div className="mt-4 h-9 w-2/3 animate-pulse rounded bg-paper-deep" />
        <div className="mt-6 grid gap-5 lg:grid-cols-[1.5fr_1fr]">
          <div className="h-[60vh] animate-pulse rounded-2xl bg-paper-deep/70" />
          <div className="space-y-4">
            <div className="h-40 animate-pulse rounded-2xl bg-paper-deep/70" />
            <div className="h-40 animate-pulse rounded-2xl bg-paper-deep/70" />
          </div>
        </div>
      </main>
    );
  }

  if (documentQuery.isError || !document) {
    return (
      <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
        <StatePanel
          state="error"
          title="ไม่พบเอกสารนี้"
          description={
            documentQuery.error instanceof ApiError
              ? documentQuery.error.message
              : "เอกสารอาจถูกลบหรือคุณไม่มีสิทธิ์เข้าถึง"
          }
          action={
            <Link
              to="/documents"
              className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-4 text-[12px] font-medium text-muted hover:border-line-strong hover:text-ink"
            >
              <ArrowLeft size={14} aria-hidden="true" />
              กลับไปหน้าเอกสาร
            </Link>
          }
        />
      </main>
    );
  }

  const summaryErrorCode =
    summaryQuery.error instanceof ApiError ? summaryQuery.error.code : undefined;
  const summaryMissing = summaryErrorCode === "SUMMARY_NOT_FOUND";

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <Link
        to="/documents"
        className="inline-flex items-center gap-1.5 text-[12px] text-muted transition-colors hover:text-ink"
      >
        <ArrowLeft size={14} aria-hidden="true" />
        กลับไปหน้าเอกสาร
      </Link>

      <PageHeader
        section="Documents"
        title={document.filename}
        description={`${formatFileSize(document.file_size)}${
          document.page_count ? ` · ${document.page_count} หน้า` : ""
        } · อัปโหลด ${formatDateTime(document.created_at)}`}
        actions={
          <>
            {pdfUrl && (
              <a
                href={pdfUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-3.5 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink"
              >
                <ExternalLink size={14} aria-hidden="true" />
                เปิด PDF
              </a>
            )}
            {(isCompleted || isFailed) && (
              <button
                type="button"
                onClick={() => reprocessMutation.mutate()}
                disabled={reprocessMutation.isPending}
                className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-3.5 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-60"
              >
                <RefreshCw
                  size={14}
                  className={reprocessMutation.isPending ? "animate-spin" : ""}
                  aria-hidden="true"
                />
                ประมวลผลใหม่
              </button>
            )}
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex h-9 items-center gap-2 rounded-full border border-danger/20 bg-danger/5 px-3.5 text-[12px] font-medium text-danger transition-colors hover:bg-danger/10"
            >
              <Trash2 size={14} aria-hidden="true" />
              ลบ
            </button>
          </>
        }
      />

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <DocumentStatusPill status={status} />
        <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
          attempt {statusQuery.data?.attempt_count ?? document.attempt_count}
        </span>
        {statusQuery.data?.processed_at && (
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
            processed {formatDateTime(statusQuery.data.processed_at)}
          </span>
        )}
        {isProcessing && (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-white px-2.5 py-1 text-[10px] text-muted">
            <Loader2 size={11} className="animate-spin" aria-hidden="true" />
            อัปเดตทุก 3 วินาที
          </span>
        )}
      </div>

      {actionError && (
        <p className="mt-4 rounded-xl border border-danger/20 bg-danger/5 px-3 py-2 text-[12px] text-danger">
          {actionError}
        </p>
      )}

      {isProcessing && (
        <section className="mt-5 overflow-hidden rounded-2xl border border-line bg-white">
          <div className="bg-dots bg-paper-deep/40 px-5 py-6">
            <div className="flex items-center gap-3">
              <span className="grid size-10 place-items-center rounded-full bg-ink text-lime">
                <Sparkles size={17} aria-hidden="true" />
              </span>
              <div>
                <p className="text-[14px] font-medium text-ink">
                  {status === "queued" ? "รอคิวประมวลผล" : "AI กำลังอ่านเอกสาร"}
                </p>
                <p className="mt-0.5 text-[12px] text-muted">
                  ระบบจะสรุปเนื้อหาและสกัด Action Items ให้อัตโนมัติ
                </p>
              </div>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              {["อ่าน PDF", "สรุปเนื้อหา", "สกัดงาน"].map((step, index) => (
                <span
                  key={step}
                  className={`rounded-full border px-3 py-1 text-[11px] ${
                    index === 0 || status === "processing"
                      ? "border-moss/20 bg-lime/20 text-moss"
                      : "border-line bg-white text-muted"
                  }`}
                >
                  {step}
                </span>
              ))}
            </div>
          </div>
        </section>
      )}

      {isFailed && (
        <section className="mt-5 rounded-2xl border border-danger/20 bg-danger/5 p-5">
          <div className="flex items-start gap-3">
            <span className="grid size-10 shrink-0 place-items-center rounded-full bg-danger/10 text-danger">
              <FileWarning size={18} aria-hidden="true" />
            </span>
            <div>
              <p className="text-[14px] font-medium text-danger">
                ประมวลผลไม่สำเร็จ
                {statusQuery.data?.error_code ? ` · ${statusQuery.data.error_code}` : ""}
              </p>
              <p className="mt-1 text-[12px] leading-6 text-danger/80">
                {translateErrorCode(statusQuery.data?.error_code)} เอกสารยังถูกเก็บไว้
                คุณสามารถแก้ไขไฟล์ต้นฉบับหรือสั่งประมวลผลใหม่ได้
              </p>
              <button
                type="button"
                onClick={() => reprocessMutation.mutate()}
                disabled={reprocessMutation.isPending}
                className="mt-3 inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white hover:bg-moss disabled:opacity-60"
              >
                <RefreshCw
                  size={14}
                  className={reprocessMutation.isPending ? "animate-spin" : ""}
                  aria-hidden="true"
                />
                ลองประมวลผลใหม่
              </button>
            </div>
          </div>
        </section>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.4fr_1fr] lg:items-start">
        <section ref={pdfSectionRef} className="min-w-0 rounded-2xl border border-line bg-white">
          <div className="flex items-center justify-between border-b border-line/70 px-4 py-3">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
              PDF preview
            </p>
            {pdfUrl && (
              <a
                href={pdfUrl}
                download={document.filename}
                className="inline-flex items-center gap-1.5 text-[11px] text-muted hover:text-ink"
              >
                <Download size={13} aria-hidden="true" />
                ดาวน์โหลด
              </a>
            )}
          </div>

          <div className="p-3">
            {fileQuery.isLoading && (
              <div className="grid h-[68vh] place-items-center rounded-xl bg-paper-deep/40">
                <Loader2 size={22} className="animate-spin text-muted" aria-hidden="true" />
              </div>
            )}

            {fileQuery.isError && (
              <StatePanel
                state="error"
                title="แสดง PDF ไม่ได้"
                description="ไฟล์อาจถูกย้ายหรือถูกลบ กรุณาลองรีเฟรช"
              />
            )}

            {pdfUrl && (
              <Suspense
                fallback={
                  <div className="grid h-[60vh] place-items-center rounded-xl bg-paper-deep/40">
                    <Loader2 size={22} className="animate-spin text-muted" aria-hidden="true" />
                  </div>
                }
              >
                <PdfViewer src={pdfUrl} title={document.filename} page={pdfPage} />
              </Suspense>
            )}
          </div>
        </section>

        <div className="space-y-5">
          <section className="rounded-2xl border border-line bg-white p-5">
            <div className="flex items-center justify-between">
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                AI summary
              </p>
              {summaryQuery.data && (
                <span className="rounded-full border border-line px-2 py-0.5 font-mono text-[9px] text-muted">
                  {summaryQuery.data.model_name}
                </span>
              )}
            </div>

            {!isCompleted && (
              <p className="mt-4 text-[12px] leading-6 text-muted">
                Summary จะแสดงเมื่อประมวลผลเสร็จ
              </p>
            )}

            {isCompleted && summaryQuery.isLoading && (
              <div className="mt-4 space-y-2">
                <div className="h-3 animate-pulse rounded bg-paper-deep" />
                <div className="h-3 animate-pulse rounded bg-paper-deep" />
                <div className="h-3 w-2/3 animate-pulse rounded bg-paper-deep" />
              </div>
            )}

            {isCompleted && summaryMissing && (
              <p className="mt-4 text-[12px] leading-6 text-muted">
                ยังไม่มี Summary สำหรับเอกสารนี้ ลองสั่งประมวลผลใหม่
              </p>
            )}

            {isCompleted && summaryQuery.isError && !summaryMissing && (
              <p className="mt-4 text-[12px] text-danger">
                {summaryQuery.error instanceof ApiError
                  ? summaryQuery.error.message
                  : "โหลด Summary ไม่สำเร็จ"}
              </p>
            )}

            {summaryQuery.data && (
              <>
                <p className="mt-3 text-[13px] leading-7 text-ink/90">
                  {summaryQuery.data.summary}
                </p>

                <div className="mt-5 border-t border-line/70 pt-4">
                  <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                    Key points
                  </p>
                  <ul className="mt-2.5 space-y-2">
                    {summaryQuery.data.key_points.map((point) => (
                      <li key={point} className="flex items-start gap-2 text-[12px] leading-6">
                        <Check
                          size={13}
                          className="mt-1 shrink-0 text-ok"
                          aria-hidden="true"
                        />
                        <span>{point}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                  Extracted tasks
                </p>
                <h2 className="mt-1 text-[14px] font-semibold tracking-tight">
                  Task Drafts{" "}
                  {drafts.length > 0 && (
                    <span className="ml-1 rounded-full bg-warn/10 px-1.5 py-0.5 font-mono text-[10px] text-warn">
                      {drafts.length}
                    </span>
                  )}
                </h2>
              </div>

              {drafts.length > 0 && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      setSelected(
                        selected.size === drafts.length
                          ? new Set()
                          : new Set(drafts.map((task) => task.id)),
                      )
                    }
                    className="text-[11px] text-muted hover:text-ink"
                  >
                    {selected.size === drafts.length ? "ยกเลิกทั้งหมด" : "เลือกทั้งหมด"}
                  </button>
                  <button
                    type="button"
                    disabled={selected.size === 0 || confirmBulkMutation.isPending}
                    onClick={() => confirmBulkMutation.mutate([...selected])}
                    className="inline-flex h-8 items-center gap-1.5 rounded-full bg-ink px-3 text-[11px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-40"
                  >
                    {confirmBulkMutation.isPending ? (
                      <Loader2 size={12} className="animate-spin" aria-hidden="true" />
                    ) : (
                      <CheckCheck size={13} aria-hidden="true" />
                    )}
                    ยืนยันที่เลือก ({selected.size})
                  </button>
                </div>
              )}
            </div>

            <div className="mt-4">
              {!isCompleted && (
                <p className="text-[12px] leading-6 text-muted">
                  Task Drafts จะแสดงหลัง AI ประมวลผลเสร็จ
                </p>
              )}

              {isCompleted && tasksQuery.isLoading && (
                <div className="space-y-2">
                  {[0, 1].map((index) => (
                    <div key={index} className="h-20 animate-pulse rounded-xl bg-paper-deep/60" />
                  ))}
                </div>
              )}

              {isCompleted && tasksQuery.isError && (
                <p className="text-[12px] text-danger">โหลด Task Drafts ไม่สำเร็จ</p>
              )}

              {isCompleted && !tasksQuery.isLoading && !tasksQuery.isError && drafts.length === 0 && (
                <StatePanel
                  state="empty"
                  title="ไม่พบ Action Items"
                  description="AI ไม่พบงานที่ต้องทำชัดเจนในเอกสารนี้ คุณสามารถสร้างงานเองได้ที่หน้าจัดการงาน"
                />
              )}

              {drafts.length > 0 && (
                <ul className="space-y-2">
                  {drafts.map((task) => (
                    <li
                      key={task.id}
                      className="rounded-xl border border-warn/25 bg-warn/[0.04] p-3.5"
                    >
                      <div className="flex items-start gap-3">
                        <input
                          type="checkbox"
                          checked={selected.has(task.id)}
                          onChange={() => toggleSelected(task.id)}
                          aria-label={`เลือก ${task.title}`}
                          className="mt-0.5 size-4 shrink-0 accent-moss"
                        />
                        <div className="min-w-0 flex-1">
                          <p className="text-[13px] font-medium text-ink">{task.title}</p>
                          {task.description && (
                            <p className="mt-1 text-[12px] leading-6 text-muted">
                              {task.description}
                            </p>
                          )}
                          <div className="mt-2 flex flex-wrap items-center gap-2.5">
                            <PriorityLabel priority={task.priority} />
                            <span className="text-line-strong">·</span>
                            <span
                              className={`text-[11px] ${
                                isOverdue(task.due_date) ? "font-medium text-danger" : "text-muted"
                              }`}
                            >
                              {task.due_date
                                ? `${isOverdue(task.due_date) ? "เลยกำหนด " : "กำหนด "}${formatDate(task.due_date)}`
                                : "ไม่ระบุวันส่ง"}
                            </span>
                            {task.source_page && (
                              <>
                                <span className="text-line-strong">·</span>
                                <span className="font-mono text-[10px] text-muted">
                                  หน้า {task.source_page}
                                </span>
                              </>
                            )}
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => confirmOneMutation.mutate(task.id)}
                          disabled={confirmOneMutation.isPending}
                          className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full border border-moss/20 bg-white px-3 text-[11px] font-medium text-moss transition-colors hover:bg-lime/30 disabled:opacity-60"
                        >
                          <Check size={12} aria-hidden="true" />
                          ยืนยัน
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              {confirmed.length > 0 && (
                <div className="mt-5 border-t border-line/70 pt-4">
                  <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                    Confirmed
                  </p>
                  <ul className="mt-2 divide-y divide-line/60">
                    {confirmed.map((task) => (
                      <ConfirmedTaskRow key={task.id} task={task} />
                    ))}
                  </ul>
                  <Link
                    to={`/tasks?document_id=${documentId}`}
                    className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-medium text-moss hover:underline"
                  >
                    จัดการงานของเอกสารนี้
                    <ExternalLink size={12} aria-hidden="true" />
                  </Link>
                </div>
              )}
            </div>
          </section>
        </div>
      </div>

      {isCompleted && (
        <ChatPanel
          documentId={documentId}
          onCitationClick={(page) => {
            setPdfPage(page);
            pdfSectionRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
          }}
        />
      )}

      <ConfirmDialog
        open={confirmDelete}
        title="ลบเอกสารนี้?"
        description="ไฟล์ PDF และ Summary จะถูกลบถาวร ส่วน Task ที่ยืนยันแล้วจะยังอยู่แต่ไม่ผูกกับเอกสาร"
        confirmLabel="ลบเอกสาร"
        danger
        loading={deleteMutation.isPending}
        onConfirm={() => deleteMutation.mutate()}
        onClose={() => {
          if (!deleteMutation.isPending) setConfirmDelete(false);
        }}
      />
    </main>
  );
}

function ConfirmedTaskRow({ task }: { task: Task }) {
  return (
    <li className="flex items-center justify-between gap-3 py-2.5">
      <div className="min-w-0">
        <p className="truncate text-[12px] font-medium text-ink/90">{task.title}</p>
        <p className="mt-0.5 text-[10px] text-muted">
          {task.due_date ? formatDate(task.due_date) : "ไม่ระบุวันส่ง"}
        </p>
      </div>
      <TaskStatusPill status={task.status} />
    </li>
  );
}
