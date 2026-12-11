import { NextRequest, NextResponse } from "next/server";
import { API_BASE } from "@/lib/api/client";
import { clearSessionCookies, isSameOriginRequest } from "@/lib/auth/serverCookies";

export async function POST(request: NextRequest) {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ detail: "Cross-origin logout is not allowed" }, { status: 403 });
  }
  const refreshToken = request.cookies.get("ibrant_refresh_token")?.value;
  let legacyToken: string | undefined;
  if (!refreshToken) {
    try {
      const body = (await request.json()) as { refresh_token?: unknown };
      if (typeof body.refresh_token === "string" && body.refresh_token.length <= 4096) {
        legacyToken = body.refresh_token;
      }
    } catch {
      // Logout still clears browser cookies when no legacy token is available.
    }
  }

  const token = refreshToken || legacyToken;
  if (token) {
    try {
      await fetch(`${API_BASE}/auth/logout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: token }),
        cache: "no-store",
      });
    } catch {
      // Local logout is still completed when the backend is offline.
    }
  }

  const response = NextResponse.json({ ok: true }, { headers: { "Cache-Control": "no-store" } });
  clearSessionCookies(response, request);
  return response;
}
