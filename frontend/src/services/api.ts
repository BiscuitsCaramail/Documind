import type { ReadinessResponse } from "../types/api";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, "");
export const API_DOCS_URL = `${API_ORIGIN}/docs`;

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

/**
 * The readiness endpoint returns 503 when a dependency is down.
 * That is still a valid, useful body for the status dashboard.
 */
export async function fetchReadiness(): Promise<ReadinessResponse> {
  const response = await fetch(`${API_BASE_URL}/health/ready`, {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  const body = await response.json().catch(() => null);

  if (response.status === 200 || response.status === 503) {
    return body as ReadinessResponse;
  }

  throw new ApiError(
    body?.error?.message ?? "ไม่สามารถเชื่อมต่อ API ได้",
    response.status,
    body?.error?.code,
  );
}
