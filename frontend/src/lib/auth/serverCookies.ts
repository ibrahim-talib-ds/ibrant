import type { NextRequest, NextResponse } from "next/server";

export interface TokenPairData {
  access_token: string;
  refresh_token: string;
  expires_in?: number;
}

export function getJwtExpiry(token: string | undefined): number | null {
  if (!token) return null;
  try {
    const segment = token.split(".")[1];
    if (!segment) return null;
    const base64 = segment.replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64 + "=".repeat((4 - (base64.length % 4)) % 4);
    const payload = JSON.parse(atob(padded)) as { exp?: unknown };
    return typeof payload.exp === "number" ? payload.exp : null;
  } catch {
    return null;
  }
}

export function cookieOptions(request: NextRequest, maxAge: number, httpOnly = true) {
  return {
    httpOnly,
    secure: request.nextUrl.protocol === "https:",
    sameSite: "lax" as const,
    path: "/",
    maxAge: Math.max(1, maxAge),
  };
}

export function attachSessionCookies(
  response: NextResponse,
  request: NextRequest,
  tokens: TokenPairData,
) {
  const now = Math.floor(Date.now() / 1000);
  const accessMaxAge =
    typeof tokens.expires_in === "number" && tokens.expires_in > 0
      ? Math.min(tokens.expires_in, 24 * 60 * 60)
      : 60 * 60;
  const refreshExpiry = getJwtExpiry(tokens.refresh_token);
  const refreshMaxAge = refreshExpiry
    ? Math.max(1, refreshExpiry - now)
    : 30 * 24 * 60 * 60;

  response.cookies.set("ibrant_access_token", tokens.access_token, cookieOptions(request, accessMaxAge));
  response.cookies.set("ibrant_refresh_token", tokens.refresh_token, cookieOptions(request, refreshMaxAge));
  // Non-sensitive presence flag lets the browser restore auth state without exposing
  // either token to JavaScript.
  response.cookies.set("ibrant_session_hint", "1", cookieOptions(request, refreshMaxAge, false));
}

export function clearSessionCookies(response: NextResponse, request?: NextRequest) {
  const secure = request?.nextUrl.protocol === "https:";
  for (const name of ["ibrant_access_token", "ibrant_refresh_token", "ibrant_session_hint"]) {
    response.cookies.set(name, "", {
      httpOnly: name !== "ibrant_session_hint",
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: 0,
    });
  }
}

export function isSameOriginRequest(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return false;

  try {
    const originUrl = new URL(origin);
    const host =
      request.headers.get("x-forwarded-host") ||
      request.headers.get("host") ||
      request.nextUrl.host;
    const forwardedProtocol = request.headers.get("x-forwarded-proto")?.split(",")[0].trim();
    const protocol = forwardedProtocol
      ? (forwardedProtocol.endsWith(":") ? forwardedProtocol : forwardedProtocol + ":")
      : request.nextUrl.protocol;
    return originUrl.host.toLowerCase() === host.toLowerCase() && originUrl.protocol === protocol;
  } catch {
    return false;
  }
}
