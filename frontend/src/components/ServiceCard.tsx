import type { LucideIcon } from "lucide-react";

import { StatusPill, type StatusTone } from "./StatusPill";

type CardStatus = "ok" | "error" | "checking";

interface ServiceCardProps {
  name: string;
  eyebrow: string;
  description: string;
  icon: LucideIcon;
  status: CardStatus;
  latencyMs?: number;
  meta?: string;
}

const statusToTone: Record<CardStatus, StatusTone> = {
  ok: "ok",
  error: "error",
  checking: "pending",
};

const statusLabel: Record<CardStatus, string> = {
  ok: "ออนไลน์",
  error: "ออฟไลน์",
  checking: "กำลังตรวจ",
};

export function ServiceCard({
  name,
  eyebrow,
  description,
  icon: Icon,
  status,
  latencyMs,
  meta,
}: ServiceCardProps) {
  return (
    <article className="group relative overflow-hidden rounded-2xl border border-line bg-white p-5 shadow-card transition-transform duration-300 hover:-translate-y-0.5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex size-11 items-center justify-center rounded-xl border border-ink/5 bg-lime-soft/70 text-moss">
          <Icon size={20} strokeWidth={1.8} aria-hidden="true" />
        </div>
        <StatusPill tone={statusToTone[status]} label={statusLabel[status]} pulse={status === "ok"} />
      </div>

      <h3 className="mt-5 text-[15px] font-semibold tracking-tight">{name}</h3>
      <p className="mt-1.5 min-h-10 text-[13px] leading-relaxed text-muted">{description}</p>

      <div className="mt-4 flex items-center justify-between border-t border-line pt-3 font-mono text-[10px] uppercase tracking-[0.14em] text-muted">
        <span>{eyebrow}</span>
        <span className="tabular-nums">
          {meta ?? (status === "ok" && typeof latencyMs === "number" ? `${latencyMs} ms` : "—")}
        </span>
      </div>
    </article>
  );
}
