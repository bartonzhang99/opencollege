"use client";

import type { TransferTrackerPlanDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { tagTone } from "./status";

export function TagSection({
  evaluations,
}: {
  readonly evaluations: TransferTrackerPlanDto["tag_evaluations"];
}) {
  const { t, locale } = useLanguage();
  const labels = {
    eligible: t.transfer.eligible,
    on_track: t.transfer.onTrack,
    at_risk: t.transfer.atRisk,
    not_eligible: t.transfer.notEligible,
    not_offered: t.transfer.notOffered,
  };
  return (
    <section className="mt-10">
      <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.tag}</h2>
      <div className="mt-4 grid gap-3">
        {evaluations.map((evaluation) => (
          <Card as="article" key={evaluation.campus_id} padding="compact">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-[16px] font-medium">{localize(evaluation.campus_name, locale)}</h3>
              <span className={`rounded-full px-3 py-1 text-[12px] ${tagTone(evaluation.status)}`}>
                {labels[evaluation.status]}
              </span>
            </div>
            <ul className="mt-3 space-y-2">
              {evaluation.reasons.map((reason) => (
                <li key={reason.code} className="text-[14px] leading-6 text-mute">
                  {localize(reason.message, locale)}
                </li>
              ))}
            </ul>
            <a
              href={evaluation.citation.sourceUrl}
              target="_blank"
              rel="noreferrer"
              className="mt-3 inline-flex min-h-[44px] items-center text-[13px] underline"
            >
              {evaluation.citation.sourceName}
            </a>
          </Card>
        ))}
      </div>
    </section>
  );
}
