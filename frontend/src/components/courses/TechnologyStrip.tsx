/* eslint-disable @next/next/no-img-element */
"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/design-system/cn";
import { canonicalTechnology, normalizeTechnology, TECHNOLOGY_CATALOG } from "@/lib/courses/technology-catalog";

interface Course {
  slug?: string;
  title?: string;
  technologies?: string[] | null;
  status?: string;
}

const LOGOS: Record<string, { slug: string; color: string }> = {
  HTML: { slug: "html5", color: "E34F26" },
  CSS: { slug: "css3", color: "1572B6" },
  JavaScript: { slug: "javascript", color: "F7DF1E" },
  Python: { slug: "python", color: "3776AB" },
  Java: { slug: "openjdk", color: "F89820" },
  C: { slug: "c", color: "A8B9CC" },
  "C++": { slug: "cplusplus", color: "00599C" },
  "C#": { slug: "dotnet", color: "239120" },
  PHP: { slug: "php", color: "777BB4" },
  SQL: { slug: "postgresql", color: "4169E1" },
  React: { slug: "react", color: "61DAFB" },
  "Next.js": { slug: "nextdotjs", color: "FFFFFF" },
  "Node.js": { slug: "nodedotjs", color: "339933" },
  TypeScript: { slug: "typescript", color: "3178C6" },
  Vue: { slug: "vuedotjs", color: "4FC08D" },
  Angular: { slug: "angular", color: "DD0031" },
  Laravel: { slug: "laravel", color: "FF2D20" },
  Django: { slug: "django", color: "44B78B" },
  Flask: { slug: "flask", color: "FFFFFF" },
  FastAPI: { slug: "fastapi", color: "009688" },
  Flutter: { slug: "flutter", color: "02569B" },
  Kotlin: { slug: "kotlin", color: "7F52FF" },
  Swift: { slug: "swift", color: "F05138" },
  Android: { slug: "android", color: "3DDC84" },
  R: { slug: "r", color: "276DC3" },
  Excel: { slug: "microsoftexcel", color: "217346" },
  "Power BI": { slug: "powerbi", color: "F2C811" },
  Tableau: { slug: "tableau", color: "E97627" },
  "Machine Learning": { slug: "scikitlearn", color: "F7931E" },
  "Deep Learning": { slug: "pytorch", color: "EE4C2C" },
  AI: { slug: "openai", color: "FFFFFF" },
  NLP: { slug: "huggingface", color: "FFD21E" },
  Robotics: { slug: "ros", color: "FFFFFF" },
  IoT: { slug: "arduino", color: "00979D" },
  Cybersecurity: { slug: "owasp", color: "FFFFFF" },
  Networking: { slug: "cisco", color: "1BA0D7" },
  Linux: { slug: "linux", color: "FCC624" },
  Git: { slug: "git", color: "F05032" },
  Docker: { slug: "docker", color: "2496ED" },
  Cloud: { slug: "googlecloud", color: "4285F4" },
  DevOps: { slug: "githubactions", color: "2088FF" },
  Figma: { slug: "figma", color: "F24E1E" },
  Databases: { slug: "postgresql", color: "4169E1" },
};

function extractCourses(payload: unknown): Course[] {
  if (Array.isArray(payload)) return payload as Course[];
  if (!payload || typeof payload !== "object") return [];
  const data = payload as Record<string, unknown>;
  for (const key of ["courses", "items", "results", "data"]) {
    if (Array.isArray(data[key])) return data[key] as Course[];
  }
  return [];
}

export function TechnologyStrip() {
  const router = useRouter();
  const [courses, setCourses] = useState<Course[]>([]);
  const [courseTechnologies, setCourseTechnologies] = useState<string[]>([]);

  useEffect(() => {
    let alive = true;

    fetch("/api/public-courses", {
      headers: { Accept: "application/json" },
      cache: "no-store",
    })
      .then((response) => {
        if (!response.ok) throw new Error("Could not load courses");
        return response.json();
      })
      .then((payload: unknown) => {
        if (!alive) return;
        const published = extractCourses(payload).filter(
          (course) => course.slug &&
            (course.status === undefined || course.status === "published")
        );
        setCourses(published);

        const names = new Map<string, string>();
        published.forEach((course) => {
          (course.technologies ?? []).forEach((technology) => {
            if (typeof technology !== "string") return;
            const name = canonicalTechnology(technology);
            const key = normalizeTechnology(name);
            if (key) names.set(key, name);
          });
        });
        setCourseTechnologies([...names.values()]);
      })
      .catch(() => {
        if (alive) {
          setCourses([]);
          setCourseTechnologies([]);
        }
      });

    return () => {
      alive = false;
    };
  }, []);

  const technologies = useMemo(
    () => [...new Set([...TECHNOLOGY_CATALOG, ...courseTechnologies])],
    [courseTechnologies]
  );

  function openTechnologyCourse(name: string) {
    const key = normalizeTechnology(name);

    const course = courses.find((item) =>
      (item.technologies ?? []).some(
        (technology) =>
          typeof technology === "string" &&
          normalizeTechnology(technology) === key
      )
    ) ?? courses.find(
      (item) => normalizeTechnology(item.title ?? "") === key
    );

    if (course?.slug) {
      router.push("/courses/" + encodeURIComponent(course.slug));
    } else {
      // If no matching published course exists, show the Academy catalogue.
      router.push("/courses");
    }
  }

  return (
    <nav
      aria-label="Open courses by technology"
      className="flex items-center gap-2 overflow-x-auto py-2.5 scrollbar-thin scrollbar-thumb-white/10 scrollbar-track-transparent"
    >
      {technologies.map((name) => {
        const logo = LOGOS[name];
        return (
          <button
            key={normalizeTechnology(name)}
            type="button"
            onClick={() => openTechnologyCourse(name)}
            title={`Open ${name} course`}
            aria-label={`Open ${name} course`}
            className={cn(
              "inline-flex flex-shrink-0 items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold whitespace-nowrap transition",
              "border-white/10 bg-white/[0.025] text-[#B7BDD0] hover:border-[#7559E8]/50 hover:bg-white/[0.07] hover:text-white"
            )}
          >
            <span className="relative flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded bg-white/10 text-[10px] font-extrabold text-[#A78BFA]">
              {name.slice(0, 1).toUpperCase()}
              {logo && (
                <img
                  src={`https://cdn.simpleicons.org/${logo.slug}/${logo.color}`}
                  alt=""
                  aria-hidden="true"
                  className="absolute inset-0 h-full w-full object-contain"
                  loading="lazy"
                  onError={(event) => {
                    event.currentTarget.style.display = "none";
                  }}
                />
              )}
            </span>
            <span>{name}</span>
          </button>
        );
      })}
    </nav>
  );
}
