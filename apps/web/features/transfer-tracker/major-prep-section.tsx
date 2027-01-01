"use client";

import type { TransferTrackerPlanDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { CourseStatus } from "./course-status";

export function MajorPrepSection({
  courses,
  onCycle,
}: {
  readonly courses: TransferTrackerPlanDto["major_prep"];
  /** Moves a course to its next status. */
  readonly onCycle: (courseId: string) => void;
}) {
  const { t, locale } = useLanguage();
  return (
    <section className="mt-10">
      <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.majorPrep}</h2>
      <p className="mt-2 text-[13px] text-mute">{t.transfer.cycleStatus}</p>
      <div className="mt-4 grid gap-3">
        {courses.map((item) => (
          <Card key={item.id} padding="none" className="min-w-0">
            <button
              type="button"
              onClick={() => onCycle(item.id)}
              className="touch flex w-full min-w-0 flex-col rounded-t-3xl px-4 pt-4 text-left sm:px-5"
            >
              <span className="flex w-full flex-wrap items-center justify-between gap-2">
                <span className="text-[16px] font-medium">{localize(item.title, locale)}</span>
                <CourseStatus status={item.status} />
              </span>
              <span className="mt-2 block break-words text-[13px] leading-6 text-mute">
                {item.courses.map((course) => `${course.code} · ${course.units}`).join("  ·  ")}
              </span>
            </button>
            <p className="px-4 pb-4 pt-1 text-[12px] text-mute sm:px-5">
              {item.priority === "required" ? t.transfer.required : t.transfer.recommended}
              {" · "}
              <a
                href={item.citation.sourceUrl}
                target="_blank"
                rel="noreferrer"
                className="underline"
              >
                {item.citation.sourceName}
              </a>
              {item.citation.agreementStatus === "unverified" ? ` · ${t.citation.unverified}` : null}
            </p>
          </Card>
        ))}
      </div>
    </section>
  );
}
