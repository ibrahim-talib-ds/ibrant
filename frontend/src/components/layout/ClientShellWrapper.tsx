"use client";

import { usePathname } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Footer } from "@/components/layout/Footer";
import { HomepageHeader, HomepageFooter } from "@/components/home/HomepageShell";
import { TechnologyStrip } from "@/components/courses/TechnologyStrip";

export function ClientShellWrapper({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  const isAuthenticatedArea =
    pathname?.startsWith("/account") ||
    pathname?.startsWith("/admin") ||
    pathname?.startsWith("/build") ||
    pathname?.startsWith("/playground");

  if (isAuthenticatedArea) {
    return <>{children}</>;
  }

  // The homepage has its own marketing shell. All other public routes retain
  // the established site-wide header and footer.
  if (pathname === "/") {
    return (
      <>
        <HomepageHeader />
        <div className="relative z-10 border-b border-white/5 bg-[#0B0F1D]/95 px-4 sm:px-6">
          <div className="mx-auto max-w-7xl"><TechnologyStrip /></div>
        </div>
        <main id="main-content" className="min-h-screen flex-1 pt-6">
          {children}
        </main>
        <HomepageFooter />
      </>
    );
  }

  return (
    <>
      <Header />
      <div className="relative z-10 border-b border-white/5 bg-[#0B0F1D]/95 px-4 sm:px-6">
        <div className="mx-auto max-w-7xl"><TechnologyStrip /></div>
      </div>
      <main className="min-h-screen flex-1 pt-6">
        {children}
      </main>
      <Footer />
    </>
  );
}
