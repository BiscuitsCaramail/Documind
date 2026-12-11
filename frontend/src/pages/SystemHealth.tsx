import {
  ArrowUpRight,
  CircleAlert,
  Database,
  HardDrive,
  RefreshCw,
  Server,
  Zap,
} from "lucide-react";

import { PageHeader } from "../components/PageHeader";
import { ServiceCard } from "../components/ServiceCard";
import { StatusPill } from "../components/StatusPill";
import { useAiQuota } from "../hooks/useAiQuota";
import { useHealth } from "../hooks/useHealth";
import { API_BASE_URL, API_DOCS_URL } from "../services/api";
import { formatDateTime, formatTime } from "../lib/format";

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
    eyebrow: "s3-compatible",
    description: "Object storage สำหรับไฟล์ PDF ต้นฉบับ",
    icon: HardDrive,
  },
] as const;

export function SystemHealth() {
  const { data, isError, isLoading, isFetching, refetch } = useHealth();
  const quota = useAiQuota();

  const services = data?.services;
  const online = Boolean(data);
  const ready = data?.status === "ok";
  const checks = [online, ...dependencyCards.map((card) => services?.[card.key]?.status === "ok")];
  const readyCount = checks.filter(Boolean).length;

  const apiStatus = isLoading ? ("checking" as const) : online ? ("ok" as const) : ("error" as const);
  const serviceStatus = (key: string) => {
    if (isLoading) return "checking" as const;
    return services?.[key]?.status === "ok" ? ("ok" as const) : ("error" as const);
  };

  return (
    <main className="mx-auto w-full max-w-[1180px] px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
      <PageHeader
        section="System health"
        title="สถานะระบบ"
        description="ตรวจสอบบริการที่ต้องพร้อมก่อนใช้งาน Document intelligence"
        actions={
          <>
            <a
              href={API_DOCS_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-9 items-center gap-2 rounded-full border border-line bg-white px-3.5 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink"
            >
              API docs
              <ArrowUpRight size={14} aria-hidden="true" />
            </a>
            <button
              type="button"
              onClick={() => void refetch()}
              disabled={isFetching}
              className="inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-60"
            >
              <RefreshCw
                size={13}
                className={isFetching ? "animate-spin" : ""}
                aria-hidden="true"
              />
              ตรวจสอบอีกครั้ง
            </button>
          </>
        }
      />

      <section className="animate-rise relative mt-6 overflow-hidden rounded-[28px] bg-ink text-white shadow-card">
        <div className="bg-dots absolute inset-0 opacity-60" aria-hidden="true" />
        <div
          className="absolute -right-24 -top-28 size-80 rounded-full bg-lime/10 blur-3xl"
          aria-hidden="true"
        />

        <div className="relative flex flex-col gap-6 p-7 sm:p-9 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              {isLoading ? (
                <StatusPill tone="pending" label="กำลังตรวจ" onDark />
              ) : ready ? (
                <StatusPill tone="ok" label="พร้อมใช้งาน" pulse onDark />
              ) : online ? (
                <StatusPill tone="error" label="ทำงานบางส่วน" onDark />
              ) : (
                <StatusPill tone="error" label="ออฟไลน์" onDark />
              )}
              <span className="rounded-full border border-white/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.16em] text-white/40">
                v{data?.version ?? "0.1.0"}
              </span>
            </div>

            <p className="mt-6 font-mono text-[64px] leading-none tracking-tight text-lime">
              {readyCount}
              <span className="text-white/25">/4</span>
            </p>
            <p className="mt-2 text-sm text-white/45">services พร้อมใช้งาน</p>

            <p className="mt-4 font-mono text-[10px] uppercase tracking-[0.16em] text-white/30">
              {data ? `ตรวจล่าสุด ${formatTime(data.timestamp)}` : "กำลังรอการเชื่อมต่อ"}
            </p>
          </div>

          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-white/30">
              API endpoint
            </p>
            <p className="mt-1.5 max-w-[320px] truncate font-mono text-[11px] text-white/60">
              {API_BASE_URL.replace(/^https?:\/\//, "")}
            </p>
          </div>
        </div>

        {isError && !data && (
          <div className="relative border-t border-white/10 bg-black/20 px-7 py-3.5 sm:px-9">
            <p className="flex flex-wrap items-center gap-2 text-xs text-amber-200/90">
              <CircleAlert size={14} aria-hidden="true" />
              API ยังไม่ตอบสนอง — ตรวจสอบว่า backend และ Docker services ทำงานอยู่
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
          {dependencyCards.map((card) => {
            const health = services?.[card.key];
            return (
              <ServiceCard
                key={card.key}
                name={card.name}
                eyebrow={card.eyebrow}
                description={card.description}
                icon={card.icon}
                status={serviceStatus(card.key)}
                latencyMs={health?.latency_ms}
              />
            );
          })}
        </div>
      </section>

      <section className="animate-rise-slow mt-8">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted">
              AI quota
            </p>
            <h2 className="mt-1 text-lg font-semibold tracking-tight">โควตา AI วันนี้</h2>
          </div>
          <p className="hidden text-[11px] text-muted sm:block">
            รีเซ็ตอัตโนมัติเที่ยงคืนเวลาไทย
          </p>
        </div>

        <div className="mt-4 rounded-2xl border border-line bg-white p-5">
          {quota.data ? (
            <>
              <div className="flex flex-wrap items-center gap-2.5">
                <StatusPill
                  tone={quota.data.paused ? "error" : "ok"}
                  label={quota.data.paused ? "หยุดชั่วคราว" : "พร้อมใช้งาน"}
                  pulse={!quota.data.paused}
                />
                <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted">
                  {quota.data.date}
                </span>
                <span className="font-mono text-[10px] text-muted">
                  กลับมาทำงาน {formatDateTime(quota.data.resume_at)}
                </span>
              </div>

              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <QuotaBar
                  label="สรุป / แชท / ดึงงาน (generation)"
                  used={quota.data.generation.used}
                  limit={quota.data.generation.limit}
                />
                <QuotaBar
                  label="ทำดัชนีค้นหา (embedding)"
                  used={quota.data.embedding.used}
                  limit={quota.data.embedding.limit}
                />
              </div>

              <p className="mt-4 text-[11px] leading-5 text-muted">
                {quota.data.paused
                  ? "ใช้โควตาครบเพดานที่ตั้งไว้ ระบบหยุด worker อัตโนมัติเพื่อไม่ให้เกินโควตาจริงของ Gemini — ไฟล์ที่รออยู่จะถูกส่งเข้าคิวใหม่ให้เองหลังเที่ยงคืน"
                  : "เมื่อใช้ถึงเพดาน ระบบจะหยุดประมวลผลและหยุดรับไฟล์ใหม่ชั่วคราว แล้วกลับมาทำงานเองในวันถัดไป"}
              </p>
            </>
          ) : quota.isError ? (
            <p className="text-[12px] text-muted">ยังอ่านสถานะโควตาไม่ได้</p>
          ) : (
            <div className="h-20 animate-pulse rounded-xl bg-paper-deep/60" />
          )}
        </div>
      </section>
    </main>
  );
}

function QuotaBar({ label, used, limit }: { label: string; used: number; limit: number }) {
  const percent = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 100;
  const tone =
    percent >= 100 ? "bg-danger" : percent >= 80 ? "bg-amber-400" : "bg-moss";

  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-[11px] text-muted">{label}</p>
        <p className="font-mono text-[11px] text-ink">
          {used}
          <span className="text-muted"> / {limit}</span>
        </p>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-paper-deep">
        <div
          className={`h-full rounded-full transition-all ${tone}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
