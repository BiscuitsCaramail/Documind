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
