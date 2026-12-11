export type ServiceState = "ok" | "error";

export interface ServiceHealth {
  status: ServiceState;
  latency_ms: number;
}

export interface ReadinessResponse {
  status: "ok" | "degraded";
  services: Record<string, ServiceHealth>;
  version: string;
  timestamp: string;
}

export interface QuotaBucket {
  used: number;
  limit: number;
  remaining: number;
}

export interface AiQuotaResponse {
  date: string;
  paused: boolean;
  paused_reason: string | null;
  resume_at: string;
  generation: QuotaBucket;
  embedding: QuotaBucket;
}
