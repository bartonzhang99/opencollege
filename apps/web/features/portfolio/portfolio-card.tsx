"use client";

import type { PortfolioDashboardDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { cardClass } from "@/components/ui/card";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { useLanguage } from "@/features/language/language-provider";
import { formatPortfolioDate } from "./format";

export function PortfolioCard({
  portfolio,
}: {
  readonly portfolio: PortfolioDashboardDto["portfolios"][number];
}) {
  const { t, locale } = useLanguage();
  return (
    <Link
      href={`/plan/${portfolio.id}`}
      className={cardClass({ className: "transition hover:border-ink" })}
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-[18px] font-semibold tracking-tight">{localize(portfolio.name, locale)}</h3>
        <span className="text-[14px] text-mute">{Math.round(portfolio.readiness_pct)}%</span>
      </div>
      <div className="mt-3">
        <ProgressMeter
          value={portfolio.readiness_pct}
          label={localize(portfolio.name, locale)}
        />
      </div>
      <p className="mt-3 text-[13px] leading-6 text-mute">
        {portfolio.schools.map((school) => localize(school.name, locale)).join(" · ")}
      </p>
      <p className="mt-2 text-[13px] text-mute">
        {t.portfolio.nextDeadline}:{" "}
        {formatPortfolioDate(portfolio.next_deadline, locale, t.portfolio.noDeadline)}
      </p>
      <span className="mt-4 inline-flex min-h-[44px] items-center text-[14px] font-medium">
        {t.portfolio.openPortfolio}
      </span>
    </Link>
  );
}
