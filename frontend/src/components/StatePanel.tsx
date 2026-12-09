import { CircleAlert, Inbox, Loader2 } from "lucide-react";
import type { ReactNode } from "react";

interface StatePanelProps {
  state: "loading" | "error" | "empty";
  title: string;
  description?: string;
  action?: ReactNode;
}

export function StatePanel({ state, title, description, action }: StatePanelProps) {
  const Icon = state === "loading" ? Loader2 : state === "error" ? CircleAlert : Inbox;

  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-line-strong/70 bg-white/60 px-6 py-12 text-center">
      <span
        className={`grid size-11 place-items-center rounded-full ${
          state === "error" ? "bg-danger/10 text-danger" : "bg-paper-deep text-muted"
        }`}
      >
        <Icon
          size={20}
          className={state === "loading" ? "animate-spin" : ""}
          aria-hidden="true"
        />
      </span>
      <p className="mt-4 text-sm font-medium text-ink">{title}</p>
      {description && <p className="mt-1.5 max-w-md text-[12px] leading-6 text-muted">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
