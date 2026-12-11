"use client";

import { AuthProvider } from "@/lib/auth/AuthContext";
import { CoursesFilterProvider } from "@/lib/context/CoursesFilterContext";

export function Providers({ children }: { children: React.ReactNode }) {
  return <AuthProvider><CoursesFilterProvider>{children}</CoursesFilterProvider></AuthProvider>;
}
