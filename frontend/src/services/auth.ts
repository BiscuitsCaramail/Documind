import type { AuthSession, LoginPayload, RegisterPayload, User } from "../types/auth";
import { apiRequest, refreshSession, setAccessToken } from "./api";

export async function login(payload: LoginPayload): Promise<AuthSession> {
  const session = await apiRequest<AuthSession>("/auth/login", {
    method: "POST",
    body: payload,
    auth: false,
  });
  setAccessToken(session.access_token);
  return session;
}

export async function register(payload: RegisterPayload): Promise<User> {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: payload,
    auth: false,
  });
}

export async function logout(): Promise<void> {
  try {
    await apiRequest<void>("/auth/logout", { method: "POST" });
  } finally {
    setAccessToken(null);
  }
}

export async function restoreSession(): Promise<AuthSession | null> {
  return refreshSession();
}

export async function fetchMe(): Promise<User> {
  return apiRequest<User>("/me");
}
