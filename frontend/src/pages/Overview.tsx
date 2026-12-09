import {
  ArrowRight,
  ArrowUpRight,
  Check,
  CircleAlert,
  Database,
  HardDrive,
  RefreshCw,
  Server,
  Sparkles,
  Zap,
} from "lucide-react";

import { ServiceCard } from "../components/ServiceCard";
import { StatusPill } from "../components/StatusPill";
import { useHealth } from "../hooks/useHealth";
import { API_BASE_URL, API_DOCS_URL } from "../services/api";

const dependencyCards = [
  {
    key: "database",
    name: "PostgreSQL",
    eyebrow: "postgres 16",
    description: "ฐานข้อมูลหลักสำหรับผู้ใช้ เอกสาร Summary และ Task",
    icon: Database,
  },
  {
    key: "redis",
    name: "Redis",
    eyebrow: "redis 7",
    description: "Celery broker, cache และ rate limit สำหรับ API",
    icon: Zap,
  },
  {
    key: "storage",
    name: "S3 Storage",
    eyebrow: "s3mock · dev",
    description: "Object storage สำหรับไฟล์ PDF (S3-compatible)",
    icon: HardDrive,
  },
] as const;

const setupItems = [
  { label: "สร้าง Git repository และโครงสร้างโปรเจกต์", done: true },
  { label: "FastAPI พร้อม health และ readiness endpoints", done: true },
  { label: "PostgreSQL, Redis และ S3 storage ผ่าน Docker Compose", done: true },
  { label: "Dockerfile ใช้ร่วมกันระหว่าง API และ Worker", done: true },
  { label: "Frontend React + TypeScript + Tailwind CSS", done: true },
  { label: "Environment variables และเอกสารเริ่มต้น", done: true },
  { label: "Frontend เชื่อมต่อ API และแสดงสถานะได้", done: true },
  { label: "Authentication ด้วย JWT และ refresh rotation", done: true },
  { label: "อัปโหลดและจัดการ PDF พร้อม ownership checks", done: true },
  { label: "Celery worker + atomic claim ประมวลผล PDF", done: true },
  { label: "Gemini summary, validation และ retry policy", done: true },
  { label: "Task model + migration 0004_tasks", done: true },
  { label: "Gemini task extraction + date normalization", done: true },
  { label: "Task drafts + confirm / bulk confirm", done: true },
  { label: "Task CRUD + transition rules", done: true },
  { label: "GET /documents/{id}/tasks + ownership checks", done: true },
];

const nextPhaseItems = [
  "Test ครบตามแผน + coverage ≥ 70%",
  "GitHub Actions + CI badge",
  "Deploy frontend / API / worker / DB / Redis / R2",
  "README + Architecture และ ER Diagram",
];

function formatTime(value?: string) {
  if (!value) return "—";
  return new Intl.DateTimeFormat("th-TH", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    timeZone: "Asia/Bangkok",
  }).format(new Date(value));
}

export function Overview() {
  const { data, isError, isLoading, isFetching, refetch } = useHealth();

  const services = data?.services;
  const database = services?.database;
  const redis = services?.redis;
  const storage = services?.storage;

  const online = Boolean(data);
  const ready = data?.status === "ok";
  const serviceChecks = [
    online,
    database?.status === "ok",
    redis?.status === "ok",
    storage?.status === "ok",
  ];
  const readyCount = serviceChecks.filter(Boolean).length;

  const checks = setupItems.map((item) =>
    item.label.includes("Frontend เชื่อมต่อ API") ? { ...item, done: online } : item,
  );
  const completedCount = checks.filter((item) => item.done).length;
  const progress = Math.round((completedCount / checks.length) * 100);

  const apiStatus = isLoading ? "checking" : online ? "ok" : "error";
  const serviceStatus = (service?: { status: "ok" | "error" }) => {
    if (isLoading) return "checking" as const;
    return service?.status === "ok" ? ("ok" as const) : ("error" as const);
  };

  const systemItems = [
    { label: "FastAPI", ok: online },
    { label: "PostgreSQL", ok: database?.status === "ok" },
    { label: "Redis", ok: redis?.status === "ok" },
    { label: "S3 storage", ok: storage?.status === "ok" },
  ];

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.2em] text-muted">
            <span>Workspace</span>
            <span className="text-line-strong">/</span>
            <span className="text-ink">Overview</span>
          </div>
          <h2 className="mt-2 text-xl font-semibold tracking-tight">ภาพรวมระบบ</h2>
        </div>

        <div className="flex items-center gap-2">
          <span className="hidden items-center gap-2 rounded-full border border-line bg-white px-3 py-1.5 font-mono text-[10px] text-muted sm:inline-flex">
            <span className={`size-1.5 rounded-full ${online ? "bg-ok" : "bg-danger"}`} />
            {API_BASE_URL.replace(/^https?:\/\//, "")}
          </span>
          <button
            type="button"
            onClick={() => void refetch()}
            disabled={isFetching}
            className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-3.5 text-xs font-medium shadow-sm transition-colors hover:border-line-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-moss focus-visible:ring-offset-2 focus-visible:ring-offset-paper disabled:opacity-60"
          >
            <RefreshCw size={13} className={isFetching ? "animate-spin" : ""} aria-hidden="true" />
            รีเฟรช
          </button>
        </div>
      </header>

      <section className="animate-rise relative mt-6 overflow-hidden rounded-[28px] bg-ink text-white shadow-card">
        <div className="bg-dots absolute inset-0 opacity-70" aria-hidden="true" />
        <div
          className="absolute -right-24 -top-28 size-80 rounded-full bg-lime/10 blur-3xl"
          aria-hidden="true"
        />

        <div className="relative grid gap-10 p-7 sm:p-9 lg:grid-cols-[1.45fr_0.9fr] lg:p-11">
          <div className="flex flex-col justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="inline-flex items-center gap-2 rounded-full border border-lime/25 bg-lime/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-lime">
                  <Sparkles size={12} aria-hidden="true" />
                  Phase 05 · Task management
                </span>
                <span className="rounded-full border border-white/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.16em] text-white/40">
                  v{data?.version ?? "0.1.0"}
                </span>
              </div>

              <h1 className="mt-6 max-w-xl text-[36px] font-semibold leading-[1.15] tracking-tight sm:text-[46px]">
                โครงสร้างพื้นฐาน
                <br />
                พร้อม<span className="text-lime">เชื่อมต่อ</span>
              </h1>

              <p className="mt-5 max-w-lg text-[14px] leading-7 text-white/55">
                DocuMind AI เปลี่ยนเอกสาร PDF ให้เป็น Summary และ Task ที่ลงมือทำได้
                หน้านี้ตรวจสอบบริการทั้งหมดที่ต้องพร้อมก่อนเริ่ม Phase ถัดไป
              </p>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <a
                href={API_DOCS_URL}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-10 items-center gap-2 rounded-full bg-lime px-4 text-[13px] font-medium text-ink transition-colors hover:bg-lime-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime focus-visible:ring-offset-2 focus-visible:ring-offset-ink"
              >
                เปิด API Docs
                <ArrowUpRight size={15} aria-hidden="true" />
              </a>
              <button
                type="button"
                onClick={() => void refetch()}
                disabled={isFetching}
                className="inline-flex h-10 items-center gap-2 rounded-full border border-white/15 px-4 text-[13px] font-medium text-white/80 transition-colors hover:bg-white/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lime focus-visible:ring-offset-2 focus-visible:ring-offset-ink disabled:opacity-60"
              >
                <RefreshCw
                  size={14}
                  className={isFetching ? "animate-spin" : ""}
                  aria-hidden="true"
                />
                ตรวจสอบอีกครั้ง
              </button>
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-white/30">
                {data ? `ล่าสุด ${formatTime(data.timestamp)}` : "กำลังรอการเชื่อมต่อ"}
              </span>
            </div>
          </div>

          <div className="relative flex flex-col justify-between rounded-2xl border border-white/10 bg-white/[0.04] p-5 backdrop-blur-sm sm:p-6">
            <div className="flex items-center justify-between gap-3">
              <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-white/35">
                System readiness
              </span>
              {isLoading ? (
                <StatusPill tone="pending" label="กำลังตรวจ" onDark />
              ) : ready ? (
                <StatusPill tone="ok" label="พร้อมใช้งาน" pulse onDark />
              ) : online ? (
                <StatusPill tone="error" label="ทำงานบางส่วน" onDark />
              ) : (
                <StatusPill tone="error" label="ออฟไลน์" onDark />
              )}
            </div>

            <div className="mt-8 flex items-end gap-3">
              <span className="font-mono text-[64px] leading-none tracking-tight text-lime">
                {readyCount}
                <span className="text-white/25">/4</span>
              </span>
              <span className="pb-2 text-sm text-white/45">services</span>
            </div>

            <div className="mt-6 space-y-2.5">
              {systemItems.map((item) => (
                <div key={item.label} className="flex items-center justify-between gap-3 text-xs">
                  <span className="flex items-center gap-2 text-white/55">
                    <span
                      className={`size-1.5 rounded-full ${item.ok ? "bg-lime" : "bg-white/20"}`}
                    />
                    {item.label}
                  </span>
                  <span
                    className={`font-mono text-[10px] uppercase tracking-[0.14em] ${
                      item.ok ? "text-lime/80" : "text-white/25"
                    }`}
                  >
                    {item.ok ? "ready" : "waiting"}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-6 flex items-center justify-between gap-3 border-t border-white/10 pt-4">
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-white/30">
                API endpoint
              </span>
              <span className="max-w-[190px] truncate font-mono text-[10px] text-white/55">
                {API_BASE_URL.replace(/^https?:\/\//, "")}
              </span>
            </div>
          </div>
        </div>

        {isError && !data && (
          <div className="relative border-t border-white/10 bg-black/20 px-7 py-3.5 sm:px-9 lg:px-11">
            <p className="flex flex-wrap items-center gap-2 text-xs text-amber-200/90">
              <CircleAlert size={14} aria-hidden="true" />
              API ยังไม่ตอบสนอง — รัน
              <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[11px]">
                docker compose up -d
              </code>
              แล้วกดตรวจสอบอีกครั้ง
            </p>
          </div>
        )}
      </section>

      <section className="animate-rise-slow mt-8">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted">
              Service health
            </p>
            <h2 className="mt-1 text-lg font-semibold tracking-tight">บริการที่เชื่อมต่อ</h2>
          </div>
          <p className="hidden text-[11px] text-muted sm:block">อัปเดตอัตโนมัติทุก 15 วินาที</p>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <ServiceCard
            name="FastAPI"
            eyebrow="rest api"
            description="Backend หลักสำหรับ auth, documents และ tasks"
            icon={Server}
            status={apiStatus}
            meta={online ? "200 ok" : undefined}
          />
          {dependencyCards.map((service) => {
            const health = services?.[service.key];
            return (
              <ServiceCard
                key={service.key}
                name={service.name}
                eyebrow={service.eyebrow}
                description={service.description}
                icon={service.icon}
                status={serviceStatus(health)}
                latencyMs={health?.latency_ms}
              />
            );
          })}
        </div>
      </section>

      <section className="mt-8 grid gap-4 lg:grid-cols-12">
        <div className="rounded-2xl border border-line bg-white p-6 shadow-card lg:col-span-7">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted">
                Phase 1 checklist
              </p>
              <h2 className="mt-1 text-lg font-semibold tracking-tight">ความคืบหน้าการติดตั้ง</h2>
            </div>
            <div className="text-right">
              <p className="font-mono text-xl leading-none tracking-tight">
                {completedCount}
                <span className="text-muted/50">/{checks.length}</span>
              </p>
              <p className="mt-1 font-mono text-[9px] uppercase tracking-[0.14em] text-muted">
                completed
              </p>
            </div>
          </div>

          <div className="mt-5 h-1.5 overflow-hidden rounded-full bg-paper-deep">
            <div
              className="h-full rounded-full bg-moss transition-[width] duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>

          <ul className="mt-5 divide-y divide-line">
            {checks.map((item) => (
              <li key={item.label} className="flex items-center gap-3 py-2.5">
                {item.done ? (
                  <span className="flex size-5 shrink-0 items-center justify-center rounded-full bg-lime text-ink">
                    <Check size={12} strokeWidth={3} aria-hidden="true" />
                  </span>
                ) : (
                  <span className="size-5 shrink-0 rounded-full border border-line-strong" />
                )}
                <span
                  className={`text-[13px] ${item.done ? "text-ink" : "text-muted"}`}
                >
                  {item.label}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="relative overflow-hidden rounded-2xl bg-moss p-6 text-white shadow-card lg:col-span-5">
          <div className="bg-dots absolute inset-0 opacity-40" aria-hidden="true" />
          <div className="relative flex h-full flex-col">
            <div className="flex items-center justify-between gap-3">
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-lime/70">
                Next up · Phase 06
              </p>
              <span className="rounded-full border border-white/15 px-2.5 py-1 font-mono text-[9px] uppercase tracking-[0.14em] text-white/50">
                next
              </span>
            </div>

            <h2 className="mt-4 text-[26px] font-semibold leading-tight tracking-tight">
              Testing
              <br />& Deployment
            </h2>
            <p className="mt-3 text-[13px] leading-6 text-white/50">
              ครอบคลุม tests และ coverage, pipeline CI, deploy จริง และเอกสาร portfolio
              พร้อม diagram ครบชุด
            </p>

            <ul className="mt-5 space-y-2.5">
              {nextPhaseItems.map((item) => (
                <li key={item} className="flex items-start gap-2.5 text-[12px] text-white/60">
                  <ArrowRight
                    size={13}
                    className="mt-0.5 shrink-0 text-lime/70"
                    aria-hidden="true"
                  />
                  {item}
                </li>
              ))}
            </ul>

            <div className="mt-auto flex items-center justify-between gap-3 border-t border-white/10 pt-4">
              <span className="text-[11px] text-white/35">Phase 5 เสร็จแล้ว · เริ่ม Phase 6</span>
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-lime/60">
                05 / 08
              </span>
            </div>
          </div>
        </div>
      </section>

      <footer className="mt-10 flex flex-col gap-2 border-t border-line pt-5 text-[11px] text-muted sm:flex-row sm:items-center sm:justify-between">
        <p>DocuMind AI · Intelligent Document & Task Automation Platform</p>
        <p className="font-mono text-[10px] uppercase tracking-[0.14em]">
          FastAPI · React · PostgreSQL · Gemini
        </p>
      </footer>
    </main>
  );
}
