import { translateErrorCode } from "../lib/errors";
import type { AuthSession } from "../types/auth";
import type { AiQuotaResponse, ReadinessResponse } from "../types/api";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, "");
export const API_DOCS_URL = `${API_ORIGIN}/docs`;

export class ApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;

  constructor(message: string, status: number, code?: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let accessToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;
let sessionHandler: ((session: AuthSession) => void) | null = null;
let refreshPromise: Promise<AuthSession | null> | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export function setSessionHandler(handler: ((session: AuthSession) => void) | null): void {
  sessionHandler = handler;
}

async function parseErrorPayload(
  payload: unknown,
  status: number,
): Promise<ApiError> {
  const error = (payload as { error?: { code?: string; message?: string; details?: unknown } })
    ?.error;
  return new ApiError(
    translateErrorCode(error?.code, error?.message),
    status,
    error?.code,
    error?.details,
  );
}

async function toApiError(response: Response): Promise<ApiError> {
  const payload = await response.json().catch(() => null);
  return parseErrorPayload(payload, response.status);
}

/**
 * Refresh the access token once across concurrent callers (single-flight).
 * The refresh token lives in an HttpOnly cookie, so credentials are required.
 */
export function refreshSession(): Promise<AuthSession | null> {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: { Accept: "application/json" },
    })
      .then(async (response) => {
        if (!response.ok) {
          accessToken = null;
          return null;
        }
        const session = (await response.json()) as AuthSession;
        accessToken = session.access_token;
        sessionHandler?.(session);
        return session;
      })
      .catch(() => {
        accessToken = null;
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  auth?: boolean;
  signal?: AbortSignal;
}

async function sendRequest(
  path: string,
  { method = "GET", body, auth = true, signal }: RequestOptions,
): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" };
  let payload: BodyInit | undefined;

  if (body !== undefined) {
    if (body instanceof FormData) {
      payload = body;
    } else {
      headers["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }
  }

  if (auth && accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }

  try {
    return await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: payload,
      signal,
      credentials: "include",
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(
      translateErrorCode("NETWORK_ERROR"),
      0,
      "NETWORK_ERROR",
    );
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const auth = options.auth ?? true;
  let response = await sendRequest(path, { ...options, auth });

  if (response.status === 401 && auth) {
    const session = await refreshSession();
    if (!session) {
      unauthorizedHandler?.();
      throw await toApiError(response);
    }
    response = await sendRequest(path, { ...options, auth });
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

export async function apiRequestBlob(
  path: string,
  signal?: AbortSignal,
): Promise<Blob> {
  let response = await sendRequest(path, { signal });

  if (response.status === 401) {
    const session = await refreshSession();
    if (!session) {
      unauthorizedHandler?.();
      throw await toApiError(response);
    }
    response = await sendRequest(path, { signal });
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  return response.blob();
}

/**
 * XHR upload so the UI can show real progress. Handles one 401 refresh retry.
 */
export function uploadWithProgress<T>(
  path: string,
  formData: FormData,
  onProgress: (percent: number) => void,
  options: { signal?: AbortSignal } = {},
): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const run = (isRetry: boolean): void => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${API_BASE_URL}${path}`);
      xhr.withCredentials = true;
      xhr.setRequestHeader("Accept", "application/json");
      if (accessToken) xhr.setRequestHeader("Authorization", `Bearer ${accessToken}`);

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status === 401 && !isRetry) {
          void refreshSession().then((session) => {
            if (!session) {
              unauthorizedHandler?.();
              reject(
                new ApiError(translateErrorCode("UNAUTHORIZED"), 401, "UNAUTHORIZED"),
              );
              return;
            }
            run(true);
          });
          return;
        }

        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText) as T);
          } catch {
            reject(new ApiError("เซิร์ฟเวอร์ตอบกลับผิดรูปแบบ", xhr.status, "INVALID_RESPONSE"));
          }
          return;
        }

        let payload: unknown = null;
        try {
          payload = JSON.parse(xhr.responseText);
        } catch {
          payload = null;
        }
        void parseErrorPayload(payload, xhr.status).then(reject);
      };

      xhr.onerror = () => {
        reject(new ApiError(translateErrorCode("NETWORK_ERROR"), 0, "NETWORK_ERROR"));
      };

      xhr.onabort = () => {
        reject(new DOMException("Upload aborted", "AbortError"));
      };

      options.signal?.addEventListener("abort", () => xhr.abort(), { once: true });
      xhr.send(formData);
    };

    run(false);
  });
}

/**
 * The readiness endpoint returns 503 when a dependency is down.
 * That is still a valid, useful body for the status dashboard.
 */
export async function fetchReadiness(): Promise<ReadinessResponse> {
  const response = await sendRequest("/health/ready", { auth: false });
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

/** Daily AI budget shared by chat and document processing. */
export async function fetchAiQuota(): Promise<AiQuotaResponse> {
  return apiRequest<AiQuotaResponse>("/health/ai-quota", { auth: false });
}
