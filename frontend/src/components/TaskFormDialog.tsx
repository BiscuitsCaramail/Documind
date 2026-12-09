import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { Modal } from "./Modal";
import { ApiError } from "../services/api";
import type { Task, TaskPriority } from "../types/tasks";
import { TASK_PRIORITY_LABELS } from "../types/tasks";

interface TaskFormValues {
  title: string;
  description: string;
  priority: TaskPriority;
  dueDate: string;
  dueDateValue: string | null;
}

interface TaskFormDialogProps {
  open: boolean;
  task?: Task | null;
  onClose: () => void;
  onSubmit: (values: TaskFormValues) => Promise<void>;
}

export function TaskFormDialog({ open, task, onClose, onSubmit }: TaskFormDialogProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<TaskPriority>("medium");
  const [dueDate, setDueDate] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    setTitle(task?.title ?? "");
    setDescription(task?.description ?? "");
    setPriority(task?.priority ?? "medium");
    setDueDate(task?.due_date ? toDateInput(task.due_date) : "");
    setError(null);
    setSubmitting(false);
  }, [open, task]);

  const submit = async () => {
    if (!title.trim()) {
      setError("กรุณากรอกชื่องาน");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        title: title.trim(),
        description: description.trim(),
        priority,
        dueDate,
        dueDateValue: dueDate ? `${dueDate}T00:00:00` : null,
      });
      onClose();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "บันทึกงานไม่สำเร็จ");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      open={open}
      title={task ? "แก้ไขงาน" : "สร้างงานใหม่"}
      description={
        task
          ? "แก้ไขรายละเอียดหรือกำหนดส่งของงานนี้"
          : "งานที่สร้างเองจะเริ่มที่สถานะรอเริ่ม (pending)"
      }
      onClose={() => {
        if (!submitting) onClose();
      }}
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            disabled={submitting}
            className="inline-flex h-9 items-center rounded-full border border-line bg-white px-4 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-60"
          >
            ยกเลิก
          </button>
          <button
            type="button"
            onClick={() => void submit()}
            disabled={submitting}
            className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-60"
          >
            {submitting && <Loader2 size={13} className="animate-spin" aria-hidden="true" />}
            {task ? "บันทึกการแก้ไข" : "สร้างงาน"}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="mb-1.5 block text-[12px] font-medium text-ink" htmlFor="task-title">
            ชื่องาน
          </label>
          <input
            id="task-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            maxLength={255}
            placeholder="เช่น ส่งรายงานสรุปให้ทีม"
            className="h-10 w-full rounded-xl border border-line bg-white px-3 text-[13px] outline-none transition-colors placeholder:text-muted/60 focus:border-moss focus:ring-2 focus:ring-moss/15"
          />
        </div>

        <div>
          <label
            className="mb-1.5 block text-[12px] font-medium text-ink"
            htmlFor="task-description"
          >
            รายละเอียด
          </label>
          <textarea
            id="task-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            maxLength={5000}
            rows={3}
            placeholder="บริบทของงาน ผู้รับผิดชอบ หรือสิ่งที่ต้องส่ง"
            className="w-full resize-y rounded-xl border border-line bg-white px-3 py-2.5 text-[13px] leading-6 outline-none transition-colors placeholder:text-muted/60 focus:border-moss focus:ring-2 focus:ring-moss/15"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label
              className="mb-1.5 block text-[12px] font-medium text-ink"
              htmlFor="task-priority"
            >
              ความสำคัญ
            </label>
            <select
              id="task-priority"
              value={priority}
              onChange={(event) => setPriority(event.target.value as TaskPriority)}
              className="h-10 w-full rounded-xl border border-line bg-white px-3 text-[13px] outline-none focus:border-moss focus:ring-2 focus:ring-moss/15"
            >
              {(Object.keys(TASK_PRIORITY_LABELS) as TaskPriority[]).map((value) => (
                <option key={value} value={value}>
                  {TASK_PRIORITY_LABELS[value]}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-[12px] font-medium text-ink" htmlFor="task-due">
              กำหนดส่ง
            </label>
            <input
              id="task-due"
              type="date"
              value={dueDate}
              onChange={(event) => setDueDate(event.target.value)}
              className="h-10 w-full rounded-xl border border-line bg-white px-3 text-[13px] outline-none focus:border-moss focus:ring-2 focus:ring-moss/15"
            />
          </div>
        </div>

        <p className="text-[11px] leading-5 text-muted">
          หากเลือกวันที่ ระบบจะถือว่ากำหนดส่งคือสิ้นวันนั้นตามเวลาไทย (23:59 น.)
        </p>

        {error && (
          <p
            role="alert"
            className="rounded-xl border border-danger/20 bg-danger/5 px-3 py-2 text-[12px] text-danger"
          >
            {error}
          </p>
        )}
      </div>
    </Modal>
  );
}

function toDateInput(value: string): string {
  return new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: "Asia/Bangkok",
  }).format(new Date(value));
}
