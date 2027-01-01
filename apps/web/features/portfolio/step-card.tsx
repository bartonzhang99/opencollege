"use client";

import type { PortfolioStepDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Button, buttonClass } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { formatPortfolioDate } from "./format";
import { useStepText } from "./use-step-text";

export function StepCard({
  step,
  pending,
  celebrating,
  onCycle,
  onDelete,
}: {
  readonly step: PortfolioStepDto;
  readonly pending: boolean;
  readonly celebrating: boolean;
  /** Moves the step to its next status. */
  readonly onCycle: () => void;
  readonly onDelete: () => void;
}) {
  const { t, locale } = useLanguage();
  const { effort } = useStepText();
  const scopeLabels = {
    shared: t.portfolio.scopeShared,
    school: t.portfolio.scopeSchool,
    submission: t.portfolio.scopeSubmission,
  };
  const statusLabels = {
    todo: t.portfolio.statusUpNext,
    in_progress: t.portfolio.statusInProgress,
    done: t.portfolio.statusDone,
  };
  return (
    <Card as="article" padding="compact" className={celebrating ? "celebrate" : ""}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[12px] text-mute">
            {scopeLabels[step.scope]}
            {step.school_name ? ` · ${localize(step.school_name, locale)}` : ""}
          </p>
          <h2 className="mt-1 text-[17px] font-medium leading-6">{localize(step.title, locale)}</h2>
          <p className="mt-2 text-[14px] leading-6 text-mute">{localize(step.tip, locale)}</p>
          <p className="mt-2 text-[13px] text-mute">
            {effort(step)}
            {step.due_date
              ? ` · ${t.portfolio.due} ${formatPortfolioDate(step.due_date, locale, t.portfolio.noDeadline)}`
              : ""}
          </p>
          {step.source_url ? (
            <a
              href={step.source_url}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex min-h-[44px] items-center text-[13px] underline"
            >
              {step.source_label || t.portfolio.source}
            </a>
          ) : null}
        </div>
        <button
          type="button"
          disabled={pending}
          onClick={onCycle}
          // Not Button, which would dim every step in the list during each save.
          className={buttonClass({
            variant: step.status === "done" ? "primary" : "outline",
            className: "shrink-0",
          })}
        >
          {statusLabels[step.status]}
        </button>
      </div>
      {step.is_custom ? (
        <Button variant="text" onClick={onDelete} className="mt-2">
          {t.portfolio.deleteStep}
        </Button>
      ) : null}
    </Card>
  );
}
