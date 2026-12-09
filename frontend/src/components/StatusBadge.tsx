import { StatusPill } from "./StatusPill";
import type { StatusTone } from "./StatusPill";
import type { DocumentStatus } from "../types/documents";
import type { TaskPriority, TaskStatus } from "../types/tasks";
import { TASK_PRIORITY_LABELS, TASK_STATUS_LABELS } from "../types/tasks";

const documentMeta: Record<
  DocumentStatus,
  { tone: StatusTone; label: string; pulse?: boolean }
> = {
  queued: { tone: "pending", label: "รอคิว" },
  processing: { tone: "warn", label: "กำลังประมวลผล", pulse: true },
  completed: { tone: "ok", label: "เสร็จแล้ว" },
  failed: { tone: "error", label: "ล้มเหลว" },
};

const taskMeta: Record<TaskStatus, { tone: StatusTone; pulse?: boolean }> = {
  draft: { tone: "warn" },
  pending: { tone: "pending" },
  in_progress: { tone: "ok", pulse: true },
  done: { tone: "ok" },
  cancelled: { tone: "neutral" },
};

const priorityMeta: Record<TaskPriority, { tone: StatusTone; label: string }> = {
  high: { tone: "error", label: "ด่วนสูง" },
  medium: { tone: "warn", label: "ปานกลาง" },
  low: { tone: "neutral", label: "ต่ำ" },
};

export function DocumentStatusPill({ status }: { status: DocumentStatus }) {
  const meta = documentMeta[status];
  return <StatusPill tone={meta.tone} label={meta.label} pulse={meta.pulse} />;
}

export function TaskStatusPill({ status }: { status: TaskStatus }) {
  const meta = taskMeta[status];
  return <StatusPill tone={meta.tone} label={TASK_STATUS_LABELS[status]} pulse={meta.pulse} />;
}

export function TaskPriorityPill({ priority }: { priority: TaskPriority }) {
  const meta = priorityMeta[priority];
  return <StatusPill tone={meta.tone} label={`ลำดับ ${meta.label}`} />;
}

export function PriorityLabel({ priority }: { priority: TaskPriority }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-[11px] text-muted">
      <span
        className={`size-1.5 rounded-full ${
          priority === "high" ? "bg-danger" : priority === "medium" ? "bg-warn" : "bg-line-strong"
        }`}
      />
      {TASK_PRIORITY_LABELS[priority]}
    </span>
  );
}
