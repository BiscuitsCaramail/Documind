import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, CalendarClock, CheckCheck, Clock3, ExternalLink, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { Pagination } from "../components/Pagination";
import { StatePanel } from "../components/StatePanel";
import { formatDate, formatDateTime } from "../lib/format";
import { ApiError } from "../services/api";
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "../services/notifications";
import type { AppNotification, NotificationType } from "../types/notifications";

const PAGE_SIZE = 20;

const typeMeta: Record<
  NotificationType,
  { label: string; icon: LucideIcon; tone: string }
> = {
  due_today: {
    label: "ครบกำหนดวันนี้",
    icon: BellRing,
    tone: "bg-danger/10 text-danger",
  },
  due_1d: {
    label: "ครบกำหนดพรุ่งนี้",
    icon: CalendarClock,
    tone: "bg-amber-100 text-amber-700",
  },
  due_3d: {
    label: "อีก 3 วัน",
    icon: Clock3,
    tone: "bg-lime/40 text-moss",
  },
};

export function Notifications() {
  const [params, setParams] = useSearchParams();
  const queryClient = useQueryClient();
  const unreadOnly = params.get("unread") === "1";
  const page = Math.max(1, Number(params.get("page") ?? "1") || 1);
  const [actionError, setActionError] = useState<string | null>(null);

  const notificationsQuery = useQuery({
    queryKey: ["notifications", { page, unreadOnly }],
    queryFn: ({ signal }) =>
      listNotifications({ page, pageSize: PAGE_SIZE, unreadOnly }, signal),
  });

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  const markReadMutation = useMutation({
    mutationFn: (id: string) => markNotificationRead(id),
    onSuccess: async () => {
      setActionError(null);
      await refresh();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "ทำเครื่องหมายว่าอ่านแล้วไม่สำเร็จ");
    },
  });

  const markAllMutation = useMutation({
    mutationFn: () => markAllNotificationsRead(),
    onSuccess: async () => {
      setActionError(null);
      await refresh();
    },
    onError: (error) => {
      setActionError(error instanceof ApiError ? error.message : "อ่านทั้งหมดไม่สำเร็จ");
    },
  });

  const setUnreadOnly = (value: boolean) => {
    const next = new URLSearchParams();
    if (value) next.set("unread", "1");
    setParams(next, { replace: true });
  };

  const setPage = (value: number) => {
    const next = new URLSearchParams(params);
    if (value <= 1) next.delete("page");
    else next.set("page", String(value));
    setParams(next, { replace: true });
  };

  const data = notificationsQuery.data;
  const unreadCount = data?.unread_count ?? 0;
  const isBusy = markReadMutation.isPending || markAllMutation.isPending;

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <PageHeader
        section="Notifications"
        title="การแจ้งเตือน"
        description="ระบบจะแจ้งเตือนงานที่ใกล้ครบกำหนดล่วงหน้า 3 วัน 1 วัน และในวันครบกำหนด (เวลาไทย 08:00)"
        actions={
          <button
            type="button"
            onClick={() => markAllMutation.mutate()}
            disabled={isBusy || unreadCount === 0}
            className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss disabled:cursor-not-allowed disabled:opacity-40"
          >
            <CheckCheck size={14} aria-hidden="true" />
            อ่านทั้งหมด
          </button>
        }
      />

      <div className="mt-6 flex flex-wrap items-center gap-1.5">
        {[
          { value: false, label: "ทั้งหมด" },
          { value: true, label: "ยังไม่อ่าน" },
        ].map((filter) => {
          const active = unreadOnly === filter.value;
          return (
            <button
              key={filter.label}
              type="button"
              onClick={() => setUnreadOnly(filter.value)}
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
          {unreadCount} unread · {data?.total ?? 0} total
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
        {notificationsQuery.isLoading && (
          <div className="space-y-2">
            {[0, 1, 2].map((index) => (
              <div key={index} className="h-24 animate-pulse rounded-2xl bg-paper-deep/60" />
            ))}
          </div>
        )}

        {notificationsQuery.isError && (
          <StatePanel
            state="error"
            title="โหลดการแจ้งเตือนไม่สำเร็จ"
            description="กรุณาตรวจสอบการเชื่อมต่อแล้วลองใหม่"
          />
        )}

        {notificationsQuery.isSuccess && (data?.items.length ?? 0) === 0 && (
          <StatePanel
            state="empty"
            title={unreadOnly ? "ไม่มีการแจ้งเตือนที่ยังไม่อ่าน" : "ยังไม่มีการแจ้งเตือน"}
            description="เมื่อมีงานที่ใกล้ครบกำหนด ระบบจะแจ้งเตือนที่นี่โดยอัตโนมัติ"
          />
        )}

        {notificationsQuery.isSuccess && (data?.items.length ?? 0) > 0 && (
          <div className="space-y-2.5">
            {data?.items.map((notification) => (
              <NotificationCard
                key={notification.id}
                notification={notification}
                busy={isBusy}
                onMarkRead={() => markReadMutation.mutate(notification.id)}
              />
            ))}
          </div>
        )}
      </section>

      <Pagination
        page={page}
        pageSize={PAGE_SIZE}
        total={data?.total ?? 0}
        onPageChange={setPage}
      />
    </main>
  );
}

function NotificationCard({
  notification,
  busy,
  onMarkRead,
}: {
  notification: AppNotification;
  busy: boolean;
  onMarkRead: () => void;
}) {
  const meta = typeMeta[notification.type];
  const Icon = meta.icon;
  const unread = notification.read_at === null;
  const taskLink = notification.document_id
    ? `/tasks?document_id=${notification.document_id}`
    : "/tasks";

  return (
    <article
      className={`flex gap-3.5 rounded-2xl border p-4 transition-colors ${
        unread ? "border-moss/30 bg-lime/5" : "border-line bg-white"
      }`}
    >
      <span
        className={`grid size-10 shrink-0 place-items-center rounded-full ${meta.tone}`}
        aria-hidden="true"
      >
        <Icon size={18} />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-[13px] font-medium text-ink">{notification.title}</h2>
          <span className="rounded-full border border-line px-2 py-0.5 font-mono text-[9px] uppercase tracking-wide text-muted">
            {meta.label}
          </span>
          {unread && (
            <span
              className="size-1.5 rounded-full bg-moss"
              aria-label="ยังไม่อ่าน"
              title="ยังไม่อ่าน"
            />
          )}
        </div>
        <p className="mt-1 text-[12px] leading-6 text-muted">{notification.body}</p>
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[10px] text-muted">
          <span>กำหนดส่ง {formatDate(notification.due_date)}</span>
          <span className="text-line-strong">·</span>
          <span>แจ้งเมื่อ {formatDateTime(notification.created_at)}</span>
        </div>
      </div>

      <div className="flex shrink-0 flex-col items-end gap-1.5">
        {unread && (
          <button
            type="button"
            onClick={onMarkRead}
            disabled={busy}
            className="rounded-full border border-line bg-white px-3 py-1 text-[11px] text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
          >
            อ่านแล้ว
          </button>
        )}
        <Link
          to={taskLink}
          className="inline-flex items-center gap-1 text-[11px] text-moss hover:underline"
        >
          ดูงาน
          <ExternalLink size={11} aria-hidden="true" />
        </Link>
      </div>
    </article>
  );
}
