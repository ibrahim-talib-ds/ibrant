import { fetchWithAuth } from "@/lib/auth/AuthContext";
import { API_BASE } from "@/lib/api/client";

export interface RealNotification {
  id: string;
  user_id: string | null;
  title: string;
  message: string;
  href: string | null;
  type: string;
  is_broadcast: boolean;
  read_at: string | null;
  created_at: string;
}

export async function fetchMyNotifications(_token: string): Promise<RealNotification[]> {
  void _token;
  const res = await fetchWithAuth(API_BASE + "/notifications", {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Unable to load notifications.");
  return await res.json();
}

export async function markNotificationRead(_token: string, id: string): Promise<boolean> {
  void _token;
  const res = await fetchWithAuth(API_BASE + "/notifications/" + id + "/read", {
    method: "POST",
  });
  return res.ok;
}

export async function markAllRead(_token: string): Promise<boolean> {
  void _token;
  const res = await fetchWithAuth(API_BASE + "/notifications/mark-all-read", {
    method: "POST",
  });
  return res.ok;
}

export async function deleteNotification(_token: string, id: string): Promise<boolean> {
  void _token;
  const res = await fetchWithAuth(API_BASE + "/notifications/" + id, {
    method: "DELETE",
  });
  return res.ok;
}
