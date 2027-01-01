"use client";

import type { PortfolioDashboardDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { cardClass } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";

export function MilestoneList({
  milestones,
}: {
  readonly milestones: PortfolioDashboardDto["milestones"];
}) {
  const { t, locale } = useLanguage();
  return (
    <section className="mt-10">
      <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.milestonesTitle}</h2>
      <ol className="mt-4 space-y-3">
        {milestones.map((milestone, index) => (
          <li
            key={milestone.key}
            className={cardClass({
              highlighted: milestone.unlocked,
              className: milestone.unlocked ? "celebrate" : "",
            })}
          >
            <div className="flex items-start gap-3">
              <span
                className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-[13px] ${
                  milestone.unlocked ? "bg-ink text-white" : "border border-line text-mute"
                }`}
                aria-hidden="true"
              >
                {milestone.unlocked ? "✓" : index + 1}
              </span>
              <div>
                <p className="text-[12px] text-mute">{milestone.unlocked ? t.portfolio.unlocked : t.portfolio.locked}</p>
                <h3 className="mt-1 text-[16px] font-medium">{localize(milestone.title, locale)}</h3>
                <p className="mt-1 text-[14px] leading-6 text-mute">{localize(milestone.detail, locale)}</p>
              </div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
