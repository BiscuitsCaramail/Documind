export type StatusTone = "ok" | "error" | "pending" | "neutral" | "warn";

const toneStyles: Record<StatusTone, string> = {
  ok: "border-ok/20 bg-ok/10 text-ok",
  error: "border-danger/20 bg-danger/10 text-danger",
  pending: "border-line-strong/60 bg-paper-deep text-muted",
  neutral: "border-line bg-white text-muted",
  warn: "border-warn/25 bg-warn/10 text-warn",
};

const dotStyles: Record<StatusTone, string> = {
  ok: "bg-ok",
  error: "bg-danger",
  pending: "bg-muted/50",
  neutral: "bg-line-strong",
  warn: "bg-warn",
};

const onDarkToneStyles: Record<StatusTone, string> = {
  ok: "border-lime/25 bg-lime/10 text-lime",
  error: "border-red-400/25 bg-red-400/10 text-red-300",
  pending: "border-white/15 bg-white/5 text-white/50",
  neutral: "border-white/15 bg-white/5 text-white/60",
  warn: "border-amber-300/25 bg-amber-300/10 text-amber-200",
};

const onDarkDotStyles: Record<StatusTone, string> = {
  ok: "bg-lime",
  error: "bg-red-400",
  pending: "bg-white/40",
  neutral: "bg-white/40",
  warn: "bg-amber-300",
};

interface StatusPillProps {
  tone: StatusTone;
  label: string;
  pulse?: boolean;
  onDark?: boolean;
}

export function StatusPill({ tone, label, pulse = false, onDark = false }: StatusPillProps) {
  const styles = onDark ? onDarkToneStyles[tone] : toneStyles[tone];
  const dots = onDark ? onDarkDotStyles[tone] : dotStyles[tone];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium leading-none ${styles}`}
    >
      <span className="relative flex size-1.5">
        {pulse && (
          <span className={`absolute inline-flex size-full animate-ping rounded-full opacity-60 ${dots}`} />
        )}
        <span className={`relative inline-flex size-1.5 rounded-full ${dots}`} />
      </span>
      {label}
    </span>
  );
}
