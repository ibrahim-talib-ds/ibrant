"use client";

export const TOKEN_KEY = "ibrant_access_token";
export const REFRESH_KEY = "ibrant_refresh_token";
export const USER_KEY = "ibrant_user";

let memoryAccessToken: string | null = null;

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  roles?: Array<{ id: string; name: string }>;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export function getToken(): string | null {
  return memoryAccessToken;
}

// Legacy migration only. New sessions never store refresh tokens in browser storage.
export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_KEY);
}

export function hasSessionHint(): boolean {
  if (typeof document === "undefined") return false;
  return document.cookie.split(";").some((part) => part.trim() === "ibrant_session_hint=1");
}

export function setTokens(access: string) {
  memoryAccessToken = access;
  if (typeof window !== "undefined") {
    // Remove browser-stored tokens from older versions after this session is upgraded.
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  }
}

export function getUser(): User | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}

export function setUser(user: User) {
  if (typeof window === "undefined") return;
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuth() {
  memoryAccessToken = null;
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}
