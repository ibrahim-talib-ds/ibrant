import { NextRequest, NextResponse } from "next/server";
import { attachSessionCookies, isSameOriginRequest, type TokenPairData } from "@/lib/auth/serverCookies";

export async function POST(request: NextRequest) {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ detail: "Cross-origin session changes are not allowed" }, { status: 403 });
  }
  try {
    const body = (await request.json()) as Partial<TokenPairData>;
    if (
      typeof body.access_token !== "string" ||
      body.access_token.length < 32 ||
      body.access_token.length > 4096 ||
      typeof body.refresh_token !== "string" ||
      body.refresh_token.length < 32 ||
      body.refresh_token.length > 4096
    ) {
      return NextResponse.json({ detail: "Invalid session token pair" }, { status: 422 });
    }

    const response = NextResponse.json(
      { ok: true },
      { headers: { "Cache-Control": "no-store", Pragma: "no-cache" } },
    );
    attachSessionCookies(response, request, {
      access_token: body.access_token,
      refresh_token: body.refresh_token,
      expires_in: typeof body.expires_in === "number" ? body.expires_in : 3600,
    });
    return response;
  } catch {
    return NextResponse.json({ detail: "Invalid session request" }, { status: 400 });
  }
}
