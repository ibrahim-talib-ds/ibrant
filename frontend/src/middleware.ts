import { NextRequest, NextResponse } from "next/server";
import { attachSessionCookies, clearSessionCookies, getJwtExpiry } from "@/lib/auth/serverCookies";

const ACCESS_COOKIE = "ibrant_access_token";
const REFRESH_COOKIE = "ibrant_refresh_token";

export async function middleware(request: NextRequest) {
  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value;
  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value;

  // Public visitors and sessions without a refresh cookie require no work.
  if (!refreshToken) return NextResponse.next();

  const expiry = getJwtExpiry(accessToken);
  const needsRefresh = !expiry || expiry * 1000 <= Date.now() + 90_000;
  if (!needsRefresh) return NextResponse.next();

  const apiBase =
    process.env.NEXT_PUBLIC_API_BASE?.trim().replace(/\/+$/, "") ||
    (process.env.NODE_ENV === "production"
      ? "https://ibrant-api.onrender.com/api/v1"
      : "http://127.0.0.1:8010/api/v1");

  try {
    const tokenResponse = await fetch(`${apiBase}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
    });

    if (tokenResponse.status === 401 || tokenResponse.status === 403) {
      request.cookies.delete(ACCESS_COOKIE);
      request.cookies.delete(REFRESH_COOKIE);
      request.cookies.delete("ibrant_session_hint");
      const response = NextResponse.next({
        request: { headers: request.headers },
      });
      clearSessionCookies(response, request);
      return response;
    }

    // Preserve the browser session through transient backend failures.
    if (!tokenResponse.ok) return NextResponse.next();

    const pair = await tokenResponse.json();
    if (typeof pair.access_token !== "string" || typeof pair.refresh_token !== "string") {
      return NextResponse.next();
    }

    // Refresh the request cookie header too, so Server Components and
    // server-rendered lesson loaders see the new token during this same request.
    request.cookies.set(ACCESS_COOKIE, pair.access_token);
    request.cookies.set(REFRESH_COOKIE, pair.refresh_token);
    request.cookies.set("ibrant_session_hint", "1");
    const response = NextResponse.next({
      request: { headers: request.headers },
    });
    attachSessionCookies(response, request, pair);
    return response;
  } catch {
    return NextResponse.next();
  }
}

export const config = {
  matcher: ["/((?!api/|_next/static|_next/image|favicon.ico|robots.txt|sitemap.xml).*)"],
};
