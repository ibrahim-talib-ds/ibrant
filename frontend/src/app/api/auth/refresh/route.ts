import { NextRequest, NextResponse } from "next/server";
import { API_BASE } from "@/lib/api/client";
import { attachSessionCookies, clearSessionCookies, isSameOriginRequest } from "@/lib/auth/serverCookies";

export async function POST(request: NextRequest) {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ detail: "Cross-origin refresh is not allowed" }, { status: 403 });
  }
  const refreshToken = request.cookies.get("ibrant_refresh_token")?.value;
  if (!refreshToken) {
    const response = NextResponse.json({ detail: "Session is missing or expired" }, { status: 401 });
    clearSessionCookies(response, request);
    response.headers.set("Cache-Control", "no-store");
    return response;
  }

  try {
    const apiResponse = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
    });

    if (apiResponse.status === 401 || apiResponse.status === 403) {
      const response = NextResponse.json({ detail: "Session has expired" }, { status: 401 });
      clearSessionCookies(response, request);
      response.headers.set("Cache-Control", "no-store");
      return response;
    }
    if (!apiResponse.ok) {
      return NextResponse.json({ detail: "Authentication service is temporarily unavailable" }, { status: 503 });
    }

    const pair = await apiResponse.json();
    if (typeof pair.access_token !== "string" || typeof pair.refresh_token !== "string") {
      return NextResponse.json({ detail: "Invalid refresh response" }, { status: 502 });
    }

    const response = NextResponse.json(
      { access_token: pair.access_token, expires_in: pair.expires_in },
      { headers: { "Cache-Control": "no-store", Pragma: "no-cache" } },
    );
    attachSessionCookies(response, request, pair);
    return response;
  } catch {
    return NextResponse.json({ detail: "Authentication service is temporarily unavailable" }, { status: 503 });
  }
}
