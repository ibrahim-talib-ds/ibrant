"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { API_BASE } from "@/lib/api/client";
import {
  clearAuth,
  getToken,
  getRefreshToken,
  getUser,
  hasSessionHint,
  setTokens,
  setUser as storeUser,
  type User,
} from "./token";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  loginWithTokens: (accessToken: string, refreshToken: string) => Promise<void>;
  register: (email: string, password: string, fullName?: string) => Promise<void>;
  logout: () => void;
  updateUser: (user: User) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function fetchMe(accessToken: string): Promise<User> {
  const response = await fetch(`${API_BASE}/users/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Session expired");
  return response.json();
}

async function persistServerSession(
  accessToken: string,
  refreshToken: string,
  expiresIn = 60 * 60,
): Promise<void> {
  const response = await fetch("/api/auth/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      access_token: accessToken,
      refresh_token: refreshToken,
      expires_in: expiresIn,
    }),
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Could not securely save your session. Please try again.");
}

function dispatchNewToken(accessToken: string) {
  setTokens(accessToken);
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("ibrant:token-refreshed", {
      detail: { accessToken },
    }));
  }
}

let refreshInFlight: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      const response = await fetch("/api/auth/refresh", {
        method: "POST",
        cache: "no-store",
      });

      if (response.ok) {
        const data = await response.json();
        if (typeof data.access_token !== "string") {
          throw new Error("Invalid session refresh response");
        }
        dispatchNewToken(data.access_token);
        return data.access_token as string;
      }

      // Migrate old sessions from the previous localStorage refresh-token design.
      const legacyRefreshToken = getRefreshToken();
      if ((response.status === 401 || response.status === 403) && legacyRefreshToken) {
        const legacyResponse = await fetch(`${API_BASE}/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: legacyRefreshToken }),
          cache: "no-store",
        });

        if (legacyResponse.ok) {
          const pair = await legacyResponse.json();
          await persistServerSession(pair.access_token, pair.refresh_token, pair.expires_in);
          dispatchNewToken(pair.access_token);
          return pair.access_token as string;
        }
        if (legacyResponse.status >= 500) {
          throw new Error("Authentication service is temporarily unavailable");
        }
      }

      if (response.status === 401 || response.status === 403) {
        clearAuth();
        void fetch("/api/auth/logout", { method: "POST", cache: "no-store" }).catch(() => undefined);
        return null;
      }
      if (!response.ok) {
        throw new Error("Authentication service is temporarily unavailable");
      }
      return null;
    })().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

function redirectToLoginAfterSessionExpiry() {
  if (typeof window === "undefined") return;
  clearAuth();
  void fetch("/api/auth/logout", { method: "POST", cache: "no-store" }).catch(() => undefined);
  window.dispatchEvent(new Event("ibrant:session-expired"));
  if (!window.location.pathname.startsWith("/login")) {
    const returnPath = window.location.pathname + window.location.search;
    window.location.replace("/login?return=" + encodeURIComponent(returnPath));
  }
}

export async function fetchWithAuth(url: string, options: RequestInit = {}): Promise<Response> {
  const makeRequest = (accessToken: string | null) => {
    const headers = new Headers(options.headers || {});
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    return fetch(url, { ...options, cache: options.cache ?? "no-store", headers });
  };

  const initialToken = getToken();
  const firstResponse = await makeRequest(initialToken);
  if (firstResponse.status !== 401) return firstResponse;
  if (!initialToken && !hasSessionHint() && !getRefreshToken()) return firstResponse;

  let nextToken: string | null;
  try {
    nextToken = await refreshAccessToken();
  } catch {
    // A network failure must not erase a valid refresh cookie.
    return firstResponse;
  }
  if (!nextToken) {
    redirectToLoginAfterSessionExpiry();
    return firstResponse;
  }

  const retryResponse = await makeRequest(nextToken);
  if (retryResponse.status === 401) redirectToLoginAfterSessionExpiry();
  return retryResponse;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const onTokenRefreshed = (event: Event) => {
      const detail = (event as CustomEvent<{ accessToken?: string }>).detail;
      if (detail?.accessToken) setToken(detail.accessToken);
    };
    const onSessionExpired = () => {
      setToken(null);
      setUser(null);
    };
    window.addEventListener("ibrant:token-refreshed", onTokenRefreshed);
    window.addEventListener("ibrant:session-expired", onSessionExpired);
    return () => {
      window.removeEventListener("ibrant:token-refreshed", onTokenRefreshed);
      window.removeEventListener("ibrant:session-expired", onSessionExpired);
    };
  }, []);

  useEffect(() => {
    let active = true;

    const initialize = async () => {
      const storedToken = getToken();
      const legacyRefreshToken = getRefreshToken();
      const storedUser = getUser();

      if (storedUser && active) setUser(storedUser);

      if (storedToken) {
        if (active) setToken(storedToken);
        try {
          const currentUser = await fetchMe(storedToken);
          if (legacyRefreshToken) {
            await persistServerSession(storedToken, legacyRefreshToken);
            setTokens(storedToken);
          }
          if (active) {
            setUser(currentUser);
            storeUser(currentUser);
          }
          return;
        } catch {
          // Access token expired or invalid; refresh below.
        }
      }

      if (legacyRefreshToken || hasSessionHint()) {
        try {
          const freshToken = await refreshAccessToken();
          if (freshToken) {
            const currentUser = await fetchMe(freshToken);
            if (active) {
              setToken(freshToken);
              setUser(currentUser);
              storeUser(currentUser);
            }
          } else if (active) {
            setToken(null);
            setUser(null);
          }
        } catch {
          // A temporary backend outage should not wipe a potentially valid session.
          if (active && storedToken) setToken(storedToken);
        }
      }
    };

    void initialize().finally(() => {
      if (active) setIsLoading(false);
    });

    return () => {
      active = false;
    };
  }, []);

  const login = async (email: string, password: string) => {
    const response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
    });

    if (!response.ok) {
      if (response.status === 401) throw new Error("Wrong email or password");
      if (response.status === 422) {
        const body = await response.json().catch(() => ({}));
        const message = Array.isArray(body.detail) ? body.detail[0]?.msg : body.detail;
        throw new Error(message || "Invalid input");
      }
      throw new Error("Login failed, please try again");
    }

    const data = await response.json();
    await persistServerSession(data.access_token, data.refresh_token, data.expires_in);
    setTokens(data.access_token);
    const currentUser = await fetchMe(data.access_token);
    storeUser(currentUser);
    setUser(currentUser);
    setToken(data.access_token);
  };

  const loginWithTokens = useCallback(async (accessToken: string, refreshToken: string) => {
    await persistServerSession(accessToken, refreshToken);
    setTokens(accessToken);
    const currentUser = await fetchMe(accessToken);
    storeUser(currentUser);
    setUser(currentUser);
    setToken(accessToken);
  }, []);

  const register = async (email: string, password: string, fullName?: string) => {
    const response = await fetch(`${API_BASE}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, full_name: fullName || null }),
      cache: "no-store",
    });
    if (!response.ok) {
      if (response.status === 409) throw new Error("This email is already registered");
      if (response.status === 422) {
        const body = await response.json().catch(() => ({}));
        const message = Array.isArray(body.detail) ? body.detail[0]?.msg : body.detail;
        throw new Error(message || "Invalid input");
      }
      throw new Error("Registration failed, please try again");
    }
    await login(email, password);
  };

  const logout = () => {
    const legacyRefreshToken = getRefreshToken();
    void fetch("/api/auth/logout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(legacyRefreshToken ? { refresh_token: legacyRefreshToken } : {}),
      keepalive: true,
    }).catch(() => undefined);
    clearAuth();
    setToken(null);
    setUser(null);
  };

  const updateUser = (updatedUser: User) => {
    setUser(updatedUser);
    storeUser(updatedUser);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isLoading,
        isAuthenticated: !!token && !!user,
        login,
        loginWithTokens,
        register,
        updateUser,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
