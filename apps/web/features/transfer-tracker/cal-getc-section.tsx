"use client";

import type { TransferTrackerPlanDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { cardClass } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { CourseStatus } from "./course-status";

export function CalGetcSection({
  plan,
  onCycle,
}: {
  readonly plan: Pick<TransferTrackerPlanDto, "cal_getc" | "unit_system">;
  /** Moves an area to its next status. */
  readonly onCycle: (areaId: string) => void;
}) {
  const { t, locale } = useLanguage();
  return (
    <section className="mt-10">
      <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.calGetc}</h2>
      <div className="mt-4 grid gap-3">
        {plan.cal_getc.map((area) => (
          <button
            key={area.id}
            type="button"
            onClick={() => onCycle(area.id)}
            className={cardClass({
              padding: "compact",
              className: "touch flex w-full min-w-0 items-center justify-between gap-3 text-left",
            })}
          >
            <span className="min-w-0">
              <span className="block text-[12px] text-mute">
                {area.code}
                {area.id === "5C" ? ` · ${t.transfer.lab}` : ""}
              </span>
              <span className="mt-1 block break-words text-[16px] font-medium">
                {localize(area.title, locale)}
              </span>
              <span className="mt-1 block text-[12px] text-mute">
                {plan.unit_system === "quarter" ? area.quarter_units : area.semester_units}{" "}
                {plan.unit_system === "quarter" ? t.transfer.unitsQuarter : t.transfer.unitsSemester}
              </span>
            </span>
            <CourseStatus status={area.status} />
          </button>
        ))}
      </div>
    </section>
  );
}
