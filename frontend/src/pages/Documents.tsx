import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Loader2, Plus, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { ConfirmDialog } from "../components/ConfirmDialog";
import { PageHeader } from "../components/PageHeader";
import { Pagination } from "../components/Pagination";
import { StatePanel } from "../components/StatePanel";
import { DocumentStatusPill } from "../components/StatusBadge";
import { UploadDropzone } from "../components/UploadDropzone";
import { formatDateTime, formatFileSize } from "../lib/format";
import { deleteDocument, listDocuments, uploadDocument } from "../services/documents";
import { ApiError } from "../services/api";
import type { DocumentItem, DocumentStatus } from "../types/documents";

const PAGE_SIZE = 10;
const MAX_FILE_SIZE = 20 * 1024 * 1024;

const filters: { value: DocumentStatus | "all"; label: string }[] = [
  { value: "all", label: "ทั้งหมด" },
  { value: "queued", label: "รอคิว" },
  { value: "processing", label: "กำลังประมวลผล" },
  { value: "completed", label: "เสร็จแล้ว" },
  { value: "failed", label: "ล้มเหลว" },
];

export function Documents() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const statusParam = params.get("status") as DocumentStatus | null;
  const status = filters.some((filter) => filter.value === statusParam)
    ? (statusParam as DocumentStatus)
    : undefined;
  const page = Math.max(1, Number(params.get("page") ?? "1") || 1);

  const [progress, setProgress] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<DocumentItem | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const documentsQuery = useQuery({
    queryKey: ["documents", { page, status: status ?? "all" }],
    queryFn: ({ signal }) => listDocuments({ page, pageSize: PAGE_SIZE, status }, signal),
    refetchInterval: (query) => {
      const items = query.state.data?.items ?? [];
      return items.some((item) => item.status === "queued" || item.status === "processing")
        ? 3000
        : false;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (documentId: string) => deleteDocument(documentId),
    onSuccess: () => {
      setPendingDelete(null);
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["tasks"] });
    },
  });

  const setFilter = (value: DocumentStatus | "all") => {
    const next = new URLSearchParams();
    if (value !== "all") next.set("status", value);
    setParams(next, { replace: true });
  };

  const setPage = (value: number) => {
    const next = new URLSearchParams(params);
    if (value <= 1) next.delete("page");
    else next.set("page", String(value));
    setParams(next, { replace: true });
  };

  const handleSelect = async (file: File) => {
    setUploadError(null);

    if (file.type && file.type !== "application/pdf") {
      setUploadError("รองรับเฉพาะไฟล์ PDF เท่านั้น");
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      setUploadError("ไฟล์มีขนาดเกิน 20 MB");
      return;
    }

    const controller = new AbortController();
    abortRef.current = controller;
    setProgress(0);

    try {
      const result = await uploadDocument(file, setProgress, controller.signal);
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      navigate(`/documents/${result.document_id}`);
    } catch (error) {
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        setUploadError(
          error instanceof ApiError ? error.message : "อัปโหลดไม่สำเร็จ กรุณาลองใหม่",
        );
      }
    } finally {
      setProgress(null);
      abortRef.current = null;
    }
  };

  const total = documentsQuery.data?.total ?? 0;

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <PageHeader
        section="Documents"
        title="เอกสารของฉัน"
        description="อัปโหลด PDF เพื่อให้ AI สรุปเนื้อหาและสกัด Action Items เป็น Task Draft"
        actions={
          <button
            type="button"
            onClick={() => document.getElementById("upload-panel")?.scrollIntoView({ behavior: "smooth" })}
            className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss"
          >
            <Plus size={14} aria-hidden="true" />
            อัปโหลด PDF
          </button>
        }
      />

      <section id="upload-panel" className="mt-6 scroll-mt-6">
        <UploadDropzone
          onSelect={(file) => void handleSelect(file)}
          disabled={progress !== null}
          progress={progress}
        />
        {uploadError && (
          <p className="mt-3 rounded-xl border border-danger/20 bg-danger/5 px-3 py-2 text-[12px] text-danger">
            {uploadError}
          </p>
        )}
      </section>

      <div className="mt-7 flex flex-wrap items-center gap-1.5">
        {filters.map((filter) => {
          const active = (status ?? "all") === filter.value;
          return (
            <button
              key={filter.value}
              type="button"
              onClick={() => setFilter(filter.value)}
              className={`rounded-full border px-3.5 py-1.5 text-[12px] transition-colors ${
                active
                  ? "border-ink bg-ink text-white"
                  : "border-line bg-white text-muted hover:border-line-strong hover:text-ink"
              }`}
            >
              {filter.label}
            </button>
          );
        })}
        <span className="ml-auto font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
          {total} files
        </span>
      </div>

      <section className="mt-3 overflow-hidden rounded-2xl border border-line bg-white">
        {documentsQuery.isLoading && (
          <div className="divide-y divide-line/70">
            {[0, 1, 2, 3].map((index) => (
              <div key={index} className="flex items-center gap-4 p-4">
                <div className="size-10 animate-pulse rounded-xl bg-paper-deep" />
                <div className="flex-1 space-y-2">
                  <div className="h-3 w-1/3 animate-pulse rounded bg-paper-deep" />
                  <div className="h-2.5 w-1/4 animate-pulse rounded bg-paper-deep/70" />
                </div>
              </div>
            ))}
          </div>
        )}

        {documentsQuery.isError && (
          <div className="p-4">
            <StatePanel
              state="error"
              title="โหลดรายการเอกสารไม่สำเร็จ"
              description="กรุณาตรวจสอบการเชื่อมต่อแล้วลองใหม่"
            />
          </div>
        )}

        {documentsQuery.isSuccess && documentsQuery.data.items.length === 0 && (
          <div className="p-4">
            <StatePanel
              state="empty"
              title={status ? "ไม่พบเอกสารในสถานะนี้" : "ยังไม่มีเอกสาร"}
              description={
                status
                  ? "ลองเลือกตัวกรองอื่น หรืออัปโหลดเอกสารใหม่"
                  : "เริ่มจากอัปโหลด PDF ที่มี text layer ระบบจะประมวลผลให้อัตโนมัติ"
              }
            />
          </div>
        )}

        {documentsQuery.isSuccess && documentsQuery.data.items.length > 0 && (
          <ul className="divide-y divide-line/70">
            {documentsQuery.data.items.map((document) => (
              <li key={document.id} className="group flex items-center gap-4 p-4">
                <Link
                  to={`/documents/${document.id}`}
                  className="grid size-10 shrink-0 place-items-center rounded-xl bg-paper-deep text-moss transition-colors group-hover:bg-lime/40"
                  aria-label={`เปิดเอกสาร ${document.filename}`}
                >
                  <FileText size={17} aria-hidden="true" />
                </Link>

                <Link to={`/documents/${document.id}`} className="min-w-0 flex-1">
                  <p className="truncate text-[13px] font-medium text-ink transition-colors group-hover:text-moss">
                    {document.filename}
                  </p>
                  <p className="mt-0.5 font-mono text-[10px] text-muted">
                    {formatFileSize(document.file_size)}
                    {document.page_count ? ` · ${document.page_count} หน้า` : ""}
                    {` · ${formatDateTime(document.created_at)}`}
                  </p>
                </Link>

                <div className="flex shrink-0 items-center gap-2">
                  <DocumentStatusPill status={document.status} />
                  <button
                    type="button"
                    onClick={() => setPendingDelete(document)}
                    aria-label={`ลบ ${document.filename}`}
                    className="grid size-8 place-items-center rounded-full border border-transparent text-muted/60 transition-colors hover:border-danger/20 hover:bg-danger/5 hover:text-danger"
                  >
                    <Trash2 size={14} aria-hidden="true" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}

        {documentsQuery.isFetching && !documentsQuery.isLoading && (
          <div className="flex items-center gap-2 border-t border-line/70 px-4 py-2 text-[11px] text-muted">
            <Loader2 size={12} className="animate-spin" aria-hidden="true" />
            กำลังอัปเดตสถานะ...
          </div>
        )}
      </section>

      <Pagination
        page={page}
        pageSize={PAGE_SIZE}
        total={total}
        onPageChange={setPage}
      />

      <ConfirmDialog
        open={pendingDelete !== null}
        title="ลบเอกสารนี้?"
        description={`“${pendingDelete?.filename ?? ""}” และ Summary จะถูกลบถาวร ส่วน Task ที่ยืนยันแล้วจะยังอยู่แต่ไม่ผูกกับเอกสาร`}
        confirmLabel="ลบเอกสาร"
        danger
        loading={deleteMutation.isPending}
        onConfirm={() => {
          if (pendingDelete) deleteMutation.mutate(pendingDelete.id);
        }}
        onClose={() => {
          if (!deleteMutation.isPending) setPendingDelete(null);
        }}
      />

      {deleteMutation.isError && (
        <p className="mt-2 text-[12px] text-danger">
          {deleteMutation.error instanceof ApiError
            ? deleteMutation.error.message
            : "ลบเอกสารไม่สำเร็จ"}
        </p>
      )}
    </main>
  );
}
