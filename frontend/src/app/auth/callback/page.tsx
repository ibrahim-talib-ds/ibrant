"use client";

import { useEffect, useRef, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { API_BASE } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";

function Callback() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { loginWithTokens } = useAuth();
  const exchangeStarted = useRef(false);

  useEffect(() => {
    if (exchangeStarted.current) return;
    exchangeStarted.current = true;

    const code = searchParams.get("code");
    const error = searchParams.get("error");

    if (error) {
      router.replace(`/login?error=${encodeURIComponent(error)}`);
      return;
    }
    if (!code) {
      router.replace("/login?error=missing_oauth_code");
      return;
    }

    let cancelled = false;
    const exchange = async () => {
      try {
        const response = await fetch(`${API_BASE}/auth/exchange`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ code }),
          cache: "no-store",
        });
        if (!response.ok) throw new Error("OAuth exchange failed");
        const tokens = await response.json();
        await loginWithTokens(tokens.access_token, tokens.refresh_token);
        if (!cancelled) router.replace("/account");
      } catch {
        if (!cancelled) router.replace("/login?error=oauth_failed");
      }
    };

    void exchange();
    return () => {
      cancelled = true;
    };
  }, [searchParams, loginWithTokens, router]);

  return (
    <div className="min-h-screen bg-[#0B0F1D] flex items-center justify-center">
      <Loader2 className="animate-spin text-[#A78BFA]" size={32} />
      <span className="sr-only">Completing secure sign-in…</span>
    </div>
  );
}

export default function OAuthCallbackPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#0B0F1D]" />}>
      <Callback />
    </Suspense>
  );
}
