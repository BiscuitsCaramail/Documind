import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ConfirmDialog } from "../components/ConfirmDialog";
import { PageHeader } from "../components/PageHeader";
import { Pagination } from "../components/Pagination";
import { StatePanel } from "../components/StatePanel";
import { TaskCard } from "../components/TaskCard";
import { TaskFormDialog } from "../components/TaskFormDialog";
import { ApiError } from "../services/api";
import { getDocument, listDocuments } from "../services/documents";
import {
  confirmTask,
  createTask,
  deleteTask,
  listTasks,
  updateTask,
} from "../services/tasks";
import type { Task, TaskStatus } from "../types/tasks";

const PAGE_SIZE = 10;

const filters: { value: TaskStatus | "all"; label: string }[] = [
  { value: "all", label: "ทั้งหมด" },
  { value: "draft", label: "Draft" },
  { value: "pending", label: "รอเริ่ม" },
  { value: "in_progress", label: "กำลังทำ" },
  { value: "done", label: "เสร็จแล้ว" },
  { value: "cancelled", label: "ยกเลิก" },
];

export function Tasks() {
  const [params, setParams] = useSearchParams();
  const queryClient = useQueryClient();

  const statusParam = params.get("status") as TaskStatus | null;
  const status = filters.some((filter) => filter.value === statusParam)
    ? (statusParam as TaskStatus)
    : undefined;
  const documentId = params.get("document_id") ?? undefined;
  const page = Math.max(1, Number(params.get("page") ?? "1") || 1);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Task | null>(null);
  const [pendingDelete, setPendingDelete] = useState<Task | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const tasksQuery = useQuery({
    queryKey: ["tasks", { page, status: status ?? "all", documentId: documentId ?? null }],
    queryFn: ({ signal }) =>
      listTasks({ page, pageSize: PAGE_SIZE, status, documentId }, signal),
  });

  const documentsQuery = useQuery({
    queryKey: ["documents", "for-task-labels"],
    queryFn: () => listDocuments({ page: 1, pageSize: 100 }),
    staleTime: 60_000,
  });

  const documentFilterQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: ({ signal }) => getDocument(documentId as string, signal),
    enabled: Boolean(documentId),
  });

  const documentNames = useMemo(() => {
    const map = new Map<string, string>();
    for (const document of documentsQuery.data?.items ?? []) {
      map.set(document.id, document.filename);
    }
    return map;
  }, [documentsQuery.data]);

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["tasks"] });
    await queryClient.invalidateQueries({ queryKey: ["documents"] });
    await queryClient.invalidateQueries({ queryKey: ["document-tasks"] });
    await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const createMutation = useMutation({
    mutationFn: (values: Parameters<typeof createTask>[0]) => createTask(values),
    onSuccess: refresh,
  });

  const updateMutation = useMutation({
    mutationFn: ({ taskId, payload }: { taskId: string; payload: Parameters<typeof updateTask>[1] }) =>
      updateTask(taskId, payload),
    onSuccess: async () => {
      setActionError(null);
      setEditing(null);
      await refresh();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "เปลี่ยนสถานะไม่สำเร็จ");
    },
  });

  const confirmMutation = useMutation({
    mutationFn: (taskId: string) => confirmTask(taskId),
    onSuccess: async () => {
      setActionError(null);
      await refresh();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ยืนยันงานไม่สำเร็จ");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (taskId: string) => deleteTask(taskId),
    onSuccess: async () => {
      setPendingDelete(null);
      await refresh();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ลบงานไม่สำเร็จ");
    },
  });

  const setFilter = (value: TaskStatus | "all") => {
    const next = new URLSearchParams();
    if (value !== "all") next.set("status", value);
    if (documentId) next.set("document_id", documentId);
    setParams(next, { replace: true });
  };

  const setPage = (value: number) => {
    const next = new URLSearchParams(params);
    if (value <= 1) next.delete("page");
    else next.set("page", String(value));
    setParams(next, { replace: true });
  };

  const openCreate = () => {
    setEditing(null);
    setFormOpen(true);
  };

  const openEdit = (task: Task) => {
    setEditing(task);
    setFormOpen(true);
  };

  const isBusy =
    confirmMutation.isPending || updateMutation.isPending || deleteMutation.isPending;
  const total = tasksQuery.data?.total ?? 0;

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <PageHeader
        section="Tasks"
        title="งานของฉัน"
        description="ยืนยัน Draft จาก AI หรือสร้างงานเอง แล้วติดตามสถานะและกำหนดส่งในที่เดียว"
        actions={
          <button
            type="button"
            onClick={openCreate}
            className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss"
          >
            <Plus size={14} aria-hidden="true" />
            สร้างงานใหม่
          </button>
        }
      />

      {documentId && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-moss/20 bg-lime/10 px-3.5 py-2.5">
          <p className="text-[12px] text-moss">
            กำลังแสดงงานของเอกสาร{" "}
            <span className="font-medium">
              {documentFilterQuery.data?.filename ?? "ที่เลือก"}
            </span>
          </p>
          <Link
            to="/tasks"
            className="inline-flex items-center gap-1 text-[11px] text-moss hover:underline"
          >
            <X size={12} aria-hidden="true" />
            ล้างตัวกรองเอกสาร
          </Link>
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-1.5">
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
          {total} tasks
        </span>
      </div>

      {actionError && (
        <div className="mt-3 flex items-start justify-between gap-3 rounded-xl border border-danger/20 bg-danger/5 px-3.5 py-2.5">
          <p className="text-[12px] leading-6 text-danger">{actionError}</p>
          <button
            type="button"
            onClick={() => setActionError(null)}
            className="text-danger/60 hover:text-danger"
            aria-label="ปิดข้อความผิดพลาด"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      )}

      <section className="mt-3">
        {tasksQuery.isLoading && (
          <div className="space-y-2">
            {[0, 1, 2].map((index) => (
              <div key={index} className="h-28 animate-pulse rounded-2xl bg-paper-deep/60" />
            ))}
          </div>
        )}

        {tasksQuery.isError && (
          <StatePanel
            state="error"
            title="โหลดรายการงานไม่สำเร็จ"
            description="กรุณาตรวจสอบการเชื่อมต่อแล้วลองใหม่"
          />
        )}

        {tasksQuery.isSuccess && tasksQuery.data.items.length === 0 && (
          <StatePanel
            state="empty"
            title={
              status === "draft"
                ? "ไม่มี Draft ที่รอยืนยัน"
                : status
                  ? "ไม่มีงานในสถานะนี้"
                  : "ยังไม่มีงาน"
            }
            description={
              status === "draft"
                ? "Draft จะถูกสร้างอัตโนมัติเมื่อประมวลผลเอกสารเสร็จ"
                : "ยืนยัน Task Draft จากเอกสาร หรือสร้างงานใหม่เพื่อเริ่มติดตาม"
            }
            action={
              <button
                type="button"
                onClick={openCreate}
                className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white hover:bg-moss"
              >
                <Plus size={14} aria-hidden="true" />
                สร้างงานใหม่
              </button>
            }
          />
        )}

        {tasksQuery.isSuccess && tasksQuery.data.items.length > 0 && (
          <div className="space-y-2.5">
            {tasksQuery.data.items.map((task) => (
              <TaskCard
                key={task.id}
                task={task}
                documentName={
                  task.document_id ? documentNames.get(task.document_id) : undefined
                }
                busy={isBusy}
                showConfirm
                onConfirm={(selected) => confirmMutation.mutate(selected.id)}
                onEdit={openEdit}
                onDelete={setPendingDelete}
                onStatusChange={(selected, nextStatus) =>
                  updateMutation.mutate({
                    taskId: selected.id,
                    payload: { status: nextStatus },
                  })
                }
              />
            ))}
          </div>
        )}
      </section>

      <Pagination page={page} pageSize={PAGE_SIZE} total={total} onPageChange={setPage} />

      <TaskFormDialog
        open={formOpen}
        task={editing}
        onClose={() => setFormOpen(false)}
        onSubmit={async (values) => {
          const payload = {
            title: values.title,
            description: values.description,
            priority: values.priority,
            due_date: values.dueDateValue,
          };
          if (editing) {
            await updateMutation.mutateAsync({ taskId: editing.id, payload });
          } else {
            await createMutation.mutateAsync(payload);
          }
        }}
      />

      <ConfirmDialog
        open={pendingDelete !== null}
        title="ลบงานนี้?"
        description={`“${pendingDelete?.title ?? ""}” จะถูกลบถาวรและไม่สามารถกู้คืนได้`}
        confirmLabel="ลบงาน"
        danger
        loading={deleteMutation.isPending}
        onConfirm={() => {
          if (pendingDelete) deleteMutation.mutate(pendingDelete.id);
        }}
        onClose={() => {
          if (!deleteMutation.isPending) setPendingDelete(null);
        }}
      />
    </main>
  );
}
