"use client";

import type { PortfolioWorkspaceDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { useLanguage } from "@/features/language/language-provider";
import { formatPortfolioDate } from "./format";

export function SchoolCard({
  school,
  onRemove,
}: {
  readonly school: PortfolioWorkspaceDto["portfolio"]["schools"][number];
  readonly onRemove: () => void;
}) {
  const { t, locale } = useLanguage();
  const tierLabels = {
    reach: t.portfolio.tierReach,
    match: t.portfolio.tierMatch,
    safety: t.portfolio.tierSafety,
  };
  return (
    <Card as="article">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-[16px] font-medium">{localize(school.name, locale)}</h3>
        <span className="text-[13px] text-mute">{Math.round(school.readiness_pct)}%</span>
      </div>
      <p className="mt-1 text-[12px] text-mute">
        {tierLabels[school.tier]}
        {school.tag_participates ? ` · ${localize(school.highlight, locale)}` : ""}
      </p>
      <div className="mt-3">
        <ProgressMeter value={school.readiness_pct} label={localize(school.name, locale)} />
      </div>
      <p className="mt-3 text-[13px] text-mute">{localize(school.status, locale)}</p>
      <p className="mt-1 text-[13px] text-mute">
        {t.portfolio.nextDeadline}: {formatPortfolioDate(school.deadline, locale, t.portfolio.noDeadline)}
      </p>
      <Button variant="text" onClick={onRemove} className="mt-2">
        {t.portfolio.removeSchool}
      </Button>
    </Card>
  );
}
