"use client";

import type { PortfolioQuickWinDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { useStepText } from "./use-step-text";

/** The one step that helps most right now. */
export function QuickWinCard({
  quick,
  pending,
  celebrating,
  onAct,
}: {
  readonly quick: PortfolioQuickWinDto | null;
  readonly pending: boolean;
  readonly celebrating: boolean;
  readonly onAct: (quick: PortfolioQuickWinDto) => void;
}) {
  const { t, locale } = useLanguage();
  const { effort } = useStepText();
  return (
    <Card as="section" padding="large" highlighted className={celebrating ? "mt-4 celebrate" : "mt-4"}>
      <p className="text-[13px] font-medium">{t.portfolio.quickWinEyebrow}</p>
      {quick ? (
        <>
          <h2 className="mt-2 text-[22px] font-semibold tracking-tight">{localize(quick.title, locale)}</h2>
          <p className="mt-2 text-[14px] leading-6 text-mute">{localize(quick.tip, locale)}</p>
          <p className="mt-3 text-[13px] text-mute">
            {`${effort(quick)} · ${localize(quick.portfolio_name, locale)}`}
          </p>
          <Button size="lg" disabled={pending} onClick={() => onAct(quick)} className="mt-4">
            {quick.action === "start" ? t.portfolio.start : t.portfolio.markDone}
          </Button>
        </>
      ) : (
        <p className="mt-2 text-[15px] leading-7">{t.portfolio.allCaughtUp}</p>
      )}
    </Card>
  );
}
