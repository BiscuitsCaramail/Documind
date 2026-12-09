import { CalendarClock, Check, Pencil, Play, RotateCcw, Trash2, X } from "lucide-react";
import { Link } from "react-router-dom";

import { TaskPriorityPill, TaskStatusPill } from "./StatusBadge";
import { formatDate, isDueSoon, isOverdue } from "../lib/format";
import type { Task, TaskStatus } from "../types/tasks";

interface TaskCardProps {
  task: Task;
  documentName?: string;
  busy?: boolean;
  showConfirm?: boolean;
  onConfirm?: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
  onStatusChange: (task: Task, status: TaskStatus) => void;
}

const priorityBorder: Record<Task["priority"], string> = {
  high: "border-l-danger",
  medium: "border-l-warn",
  low: "border-l-line-strong",
};

export function TaskCard({
  task,
  documentName,
  busy = false,
  showConfirm = false,
  onConfirm,
  onEdit,
  onDelete,
  onStatusChange,
}: TaskCardProps) {
  const overdue = task.status !== "done" && task.status !== "cancelled" && isOverdue(task.due_date);
  const dueSoon = task.status !== "done" && task.status !== "cancelled" && isDueSoon(task.due_date);
  const isDraft = task.status === "draft";

  return (
    <article
      className={`rounded-2xl border border-line border-l-[3px] bg-white p-4 ${
        priorityBorder[task.priority]
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-[13.5px] font-medium text-ink">{task.title}</h3>
            <TaskStatusPill status={task.status} />
            {overdue && (
              <span className="rounded-full bg-danger/10 px-2 py-0.5 text-[10px] font-medium text-danger">
                เลยกำหนด
              </span>
            )}
            {!overdue && dueSoon && (
              <span className="rounded-full bg-warn/10 px-2 py-0.5 text-[10px] font-medium text-warn">
                ใกล้ถึงกำหนด
              </span>
            )}
          </div>

          {task.description && (
            <p className="mt-1.5 text-[12px] leading-6 text-muted">{task.description}</p>
          )}

          <div className="mt-2.5 flex flex-wrap items-center gap-x-2.5 gap-y-1.5">
            <TaskPriorityPill priority={task.priority} />
            <span className="text-line-strong">·</span>
            <span
              className={`inline-flex items-center gap-1 text-[11px] ${
                overdue ? "font-medium text-danger" : "text-muted"
              }`}
            >
              <CalendarClock size={12} aria-hidden="true" />
              {task.due_date ? formatDate(task.due_date) : "ไม่ระบุวันส่ง"}
            </span>

            {task.document_id && (
              <>
                <span className="text-line-strong">·</span>
                <Link
                  to={`/documents/${task.document_id}`}
                  className="max-w-[220px] truncate text-[11px] text-moss underline-offset-4 hover:underline"
                >
                  {documentName ?? "เอกสารต้นทาง"}
                </Link>
              </>
            )}

            {task.source_page && (
              <>
                <span className="text-line-strong">·</span>
                <span className="font-mono text-[10px] text-muted">หน้า {task.source_page}</span>
              </>
            )}
          </div>
        </div>

        <div className="flex items-center gap-1">
          {isDraft && showConfirm && onConfirm && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onConfirm(task)}
              className="inline-flex h-8 items-center gap-1.5 rounded-full bg-ink px-3 text-[11px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-50"
            >
              <Check size={12} aria-hidden="true" />
              ยืนยัน
            </button>
          )}
          {!isDraft && (
            <button
              type="button"
              onClick={() => onEdit(task)}
              aria-label={`แก้ไข ${task.title}`}
              className="grid size-8 place-items-center rounded-full text-muted/70 transition-colors hover:bg-paper-deep hover:text-ink"
            >
              <Pencil size={13} aria-hidden="true" />
            </button>
          )}
          <button
            type="button"
            onClick={() => onDelete(task)}
            aria-label={`ลบ ${task.title}`}
            className="grid size-8 place-items-center rounded-full text-muted/70 transition-colors hover:bg-danger/5 hover:text-danger"
          >
            <Trash2 size={13} aria-hidden="true" />
          </button>
        </div>
      </div>

      {!isDraft && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-line/60 pt-3">
          {task.status === "pending" && (
            <ActionButton
              icon={Play}
              label="เริ่มทำ"
              disabled={busy}
              onClick={() => onStatusChange(task, "in_progress")}
            />
          )}
          {task.status === "in_progress" && (
            <ActionButton
              icon={Check}
              label="ทำเสร็จ"
              disabled={busy}
              onClick={() => onStatusChange(task, "done")}
            />
          )}
          {task.status === "done" && (
            <ActionButton
              icon={RotateCcw}
              label="เปิดใหม่"
              disabled={busy}
              onClick={() => onStatusChange(task, "in_progress")}
            />
          )}
          {task.status === "cancelled" && (
            <ActionButton
              icon={RotateCcw}
              label="เปิดใหม่"
              disabled={busy}
              onClick={() => onStatusChange(task, "pending")}
            />
          )}
          {(task.status === "pending" || task.status === "in_progress") && (
            <>
              {task.status === "pending" && (
                <ActionButton
                  icon={Check}
                  label="ทำเสร็จ"
                  disabled={busy}
                  onClick={() => onStatusChange(task, "done")}
                />
              )}
              <ActionButton
                icon={X}
                label="ยกเลิก"
                disabled={busy}
                onClick={() => onStatusChange(task, "cancelled")}
                danger
              />
            </>
          )}
        </div>
      )}
    </article>
  );
}

function ActionButton({
  icon: Icon,
  label,
  onClick,
  disabled,
  danger = false,
}: {
  icon: typeof Play;
  label: string;
  onClick: () => void;
  disabled?: boolean;
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex h-7 items-center gap-1.5 rounded-full border px-2.5 text-[11px] transition-colors disabled:opacity-50 ${
        danger
          ? "border-danger/20 text-danger hover:bg-danger/5"
          : "border-line text-muted hover:border-line-strong hover:text-ink"
      }`}
    >
      <Icon size={12} aria-hidden="true" />
      {label}
    </button>
  );
}
