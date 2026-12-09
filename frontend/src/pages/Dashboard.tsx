import { useQuery } from "@tanstack/react-query";
import {
  ArrowUpRight,
  CalendarClock,
  CheckCircle2,
  FileText,
  ListChecks,
  Plus,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { DocumentStatusPill, PriorityLabel } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { formatDate, formatDateTime, isOverdue, todayLabel } from "../lib/format";
import { listDocuments } from "../services/documents";
import { listTasks } from "../services/tasks";
import type { Task } from "../types/tasks";

export function Dashboard() {
  const { user } = useAuth();

  const countQuery = useQuery({
    queryKey: ["dashboard", "counts"],
    queryFn: async () => {
      const [documents, draft, pending, inProgress, done] = await Promise.all([
        listDocuments({ page: 1, pageSize: 1 }),
        listTasks({ page: 1, pageSize: 1, status: "draft" }),
        listTasks({ page: 1, pageSize: 1, status: "pending" }),
        listTasks({ page: 1, pageSize: 1, status: "in_progress" }),
        listTasks({ page: 1, pageSize: 1, status: "done" }),
      ]);
      return {
        documents: documents.total,
        draft: draft.total,
        pending: pending.total,
        inProgress: inProgress.total,
        done: done.total,
      };
    },
  });

  const recentQuery = useQuery({
    queryKey: ["documents", "recent"],
    queryFn: () => listDocuments({ page: 1, pageSize: 5 }),
  });

  const upcomingQuery = useQuery({
    queryKey: ["tasks", "upcoming"],
    queryFn: async () => {
      const [pending, inProgress] = await Promise.all([
        listTasks({ page: 1, pageSize: 20, status: "pending" }),
        listTasks({ page: 1, pageSize: 20, status: "in_progress" }),
      ]);
      return [...pending.items, ...inProgress.items]
        .filter((task) => task.due_date)
        .sort(
          (a, b) =>
            new Date(a.due_date as string).getTime() - new Date(b.due_date as string).getTime(),
        )
        .slice(0, 5);
    },
  });

  const counts = countQuery.data;
  const firstName = user?.name.split(/\s+/)[0] ?? "";

  const stats = [
    {
      label: "เอกสารทั้งหมด",
      value: counts?.documents,
      icon: FileText,
      to: "/documents",
    },
    {
      label: "Draft รอยืนยัน",
      value: counts?.draft,
      icon: Sparkles,
      to: "/tasks?status=draft",
      accent: true,
    },
    {
      label: "งานที่กำลังทำ",
      value: (counts?.pending ?? 0) + (counts?.inProgress ?? 0),
      icon: CalendarClock,
      to: "/tasks?status=in_progress",
    },
    {
      label: "งานที่เสร็จแล้ว",
      value: counts?.done,
      icon: CheckCircle2,
      to: "/tasks?status=done",
    },
  ];

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <PageHeader
        section="Dashboard"
        title={`สวัสดี ${firstName}`}
        description={todayLabel()}
        actions={
          <>
            <Link
              to="/documents"
              className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss"
            >
              <Plus size={14} aria-hidden="true" />
              อัปโหลดเอกสาร
            </Link>
            <Link
              to="/tasks"
              className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-4 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink"
            >
              <ListChecks size={14} aria-hidden="true" />
              ดูงานทั้งหมด
            </Link>
          </>
        }
      />

      <section className="mt-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Link
              key={stat.label}
              to={stat.to}
              className={`group relative overflow-hidden rounded-2xl border p-5 transition-colors ${
                stat.accent
                  ? "border-ink bg-ink text-white"
                  : "border-line bg-white text-ink hover:border-line-strong"
              }`}
            >
              {stat.accent && (
                <div className="bg-dots absolute inset-0 opacity-40" aria-hidden="true" />
              )}
              <div className="relative flex items-start justify-between">
                <span
                  className={`grid size-9 place-items-center rounded-full ${
                    stat.accent ? "bg-lime text-ink" : "bg-paper-deep text-moss"
                  }`}
                >
                  <Icon size={16} aria-hidden="true" />
                </span>
                <ArrowUpRight
                  size={15}
                  className={stat.accent ? "text-white/35" : "text-line-strong"}
                  aria-hidden="true"
                />
              </div>
              <p
                className={`relative mt-6 font-mono text-[32px] leading-none tracking-tight ${
                  stat.accent ? "text-lime" : "text-ink"
                }`}
              >
                {stat.value ?? "—"}
              </p>
              <p
                className={`relative mt-2 text-[12px] ${
                  stat.accent ? "text-white/55" : "text-muted"
                }`}
              >
                {stat.label}
              </p>
            </Link>
          );
        })}
      </section>

      {countQuery.isError && (
        <p className="mt-4 rounded-xl border border-danger/20 bg-danger/5 px-3 py-2 text-[12px] text-danger">
          โหลดตัวเลขภาพรวมไม่สำเร็จ กรุณารีเฟรชหน้า
        </p>
      )}

      <div className="mt-6 grid gap-5 xl:grid-cols-2">
        <section className="rounded-2xl border border-line bg-white p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                Next deadlines
              </p>
              <h2 className="mt-1 text-[15px] font-semibold tracking-tight">กำหนดส่งถัดไป</h2>
            </div>
            <Link
              to="/tasks"
              className="text-[12px] font-medium text-moss underline-offset-4 hover:underline"
            >
              ดูทั้งหมด
            </Link>
          </div>

          <div className="mt-4">
            {upcomingQuery.isLoading && (
              <div className="space-y-2">
                {[0, 1, 2].map((index) => (
                  <div key={index} className="h-14 animate-pulse rounded-xl bg-paper-deep/60" />
                ))}
              </div>
            )}

            {upcomingQuery.isError && (
              <StatePanel
                state="error"
                title="โหลดรายการงานไม่สำเร็จ"
                description="กรุณาลองรีเฟรชอีกครั้ง"
              />
            )}

            {upcomingQuery.isSuccess && upcomingQuery.data.length === 0 && (
              <StatePanel
                state="empty"
                title="ยังไม่มีงานที่กำหนดวันส่ง"
                description="ยืนยัน Task Draft จากเอกสาร หรือสร้างงานใหม่เพื่อเริ่มติดตาม"
                action={
                  <Link
                    to="/tasks"
                    className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-4 text-[12px] font-medium text-muted hover:border-line-strong hover:text-ink"
                  >
                    <Plus size={14} aria-hidden="true" />
                    สร้างงานใหม่
                  </Link>
                }
              />
            )}

            {upcomingQuery.isSuccess && upcomingQuery.data.length > 0 && (
              <ul className="divide-y divide-line/70">
                {upcomingQuery.data.map((task) => (
                  <UpcomingTaskRow key={task.id} task={task} />
                ))}
              </ul>
            )}
          </div>
        </section>

        <section className="rounded-2xl border border-line bg-white p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                Recent files
              </p>
              <h2 className="mt-1 text-[15px] font-semibold tracking-tight">เอกสารล่าสุด</h2>
            </div>
            <Link
              to="/documents"
              className="text-[12px] font-medium text-moss underline-offset-4 hover:underline"
            >
              ดูทั้งหมด
            </Link>
          </div>

          <div className="mt-4">
            {recentQuery.isLoading && (
              <div className="space-y-2">
                {[0, 1, 2].map((index) => (
                  <div key={index} className="h-14 animate-pulse rounded-xl bg-paper-deep/60" />
                ))}
              </div>
            )}

            {recentQuery.isError && (
              <StatePanel
                state="error"
                title="โหลดรายการเอกสารไม่สำเร็จ"
                description="กรุณาลองรีเฟรชอีกครั้ง"
              />
            )}

            {recentQuery.isSuccess && recentQuery.data.items.length === 0 && (
              <StatePanel
                state="empty"
                title="ยังไม่มีเอกสาร"
                description="อัปโหลด PDF เพื่อให้ AI สรุปและสกัดงานให้คุณ"
                action={
                  <Link
                    to="/documents"
                    className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white hover:bg-moss"
                  >
                    <Plus size={14} aria-hidden="true" />
                    อัปโหลดเอกสาร
                  </Link>
                }
              />
            )}

            {recentQuery.isSuccess && recentQuery.data.items.length > 0 && (
              <ul className="divide-y divide-line/70">
                {recentQuery.data.items.map((document) => (
                  <li key={document.id}>
                    <Link
                      to={`/documents/${document.id}`}
                      className="flex items-center justify-between gap-3 py-3 transition-colors hover:text-moss"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-[13px] font-medium">{document.filename}</p>
                        <p className="mt-0.5 font-mono text-[10px] text-muted">
                          {formatDateTime(document.created_at)}
                          {document.page_count ? ` · ${document.page_count} หน้า` : ""}
                        </p>
                      </div>
                      <DocumentStatusPill status={document.status} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}

function UpcomingTaskRow({ task }: { task: Task }) {
  const overdue = isOverdue(task.due_date);

  return (
    <li className="flex items-center justify-between gap-3 py-3">
      <div className="min-w-0">
        <Link
          to={task.document_id ? `/documents/${task.document_id}` : "/tasks"}
          className="truncate text-[13px] font-medium transition-colors hover:text-moss"
        >
          {task.title}
        </Link>
        <div className="mt-1 flex items-center gap-2">
          <PriorityLabel priority={task.priority} />
          <span className="text-line-strong">·</span>
          <span
            className={`text-[11px] ${overdue ? "font-medium text-danger" : "text-muted"}`}
          >
            {overdue ? "เลยกำหนด " : "กำหนด "}
            {formatDate(task.due_date)}
          </span>
        </div>
      </div>
      <span className="shrink-0 rounded-full border border-line px-2 py-0.5 text-[10px] text-muted">
        {task.status === "in_progress" ? "กำลังทำ" : "รอเริ่ม"}
      </span>
    </li>
  );
}
