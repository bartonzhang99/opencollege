"use client";

import type { PortfolioDashboardDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Card } from "@/components/ui/card";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { useLanguage } from "@/features/language/language-provider";
import { fill } from "@/lib/fill";

/** The stage, progress, streak and milestones across all portfolios. */
export function ReadinessSummary({ hero }: { readonly hero: PortfolioDashboardDto["hero"] }) {
  const { t, locale } = useLanguage();
  return (
    <Card as="section" padding="large" className="mt-6">
      <p className="inline-flex min-h-[32px] items-center rounded-full bg-ink px-3 text-[13px] text-white">
        {localize(hero.stage, locale)}
      </p>
      <div className="mt-4">
        <ProgressMeter
          value={hero.readiness_pct}
          label={fill(t.portfolio.readiness, { pct: Math.round(hero.readiness_pct) })}
        />
      </div>
      <div className="mt-4 grid grid-cols-1 gap-2 text-[14px] min-[400px]:grid-cols-3">
        <p>
          {fill(t.portfolio.stepsDone, {
            done: hero.steps_completed,
            total: hero.steps_total,
          })}
        </p>
        <p>{fill(t.portfolio.streak, { count: hero.streak_days })}</p>
        <p>
          {fill(t.portfolio.milestonesOf, {
            done: hero.milestones_reached,
            total: hero.milestones_total,
          })}
        </p>
      </div>
    </Card>
  );
}
