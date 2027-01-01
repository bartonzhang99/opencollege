"use client";

import type { PortfolioWorkspaceDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { ToggleButton } from "@/components/ui/toggle-button";
import { useLanguage } from "@/features/language/language-provider";
import { SCOPE_FILTERS, type StepFilter } from "./step-filter";

export function StepFilters({
  stages,
  filter,
  onChange,
}: {
  readonly stages: PortfolioWorkspaceDto["stages"];
  readonly filter: StepFilter;
  readonly onChange: (filter: StepFilter) => void;
}) {
  const { t, locale } = useLanguage();
  const update = (change: Partial<StepFilter>) => onChange({ ...filter, ...change });
  return (
    <>
      <ol className="mt-6 grid grid-cols-2 gap-2 lg:grid-cols-4" aria-label={t.portfolio.workspaceEyebrow}>
        {stages.map((stage, index) => (
          <li key={stage.key}>
            <button
              type="button"
              aria-pressed={filter.stage === stage.key}
              onClick={() => update({ stage: filter.stage === stage.key ? null : stage.key })}
              className={`flex min-h-[44px] w-full items-center gap-2 rounded-2xl border bg-white px-3 py-3 text-left ${
                filter.stage === stage.key || (filter.stage === null && stage.state === "current")
                  ? "border-ink"
                  : "border-line"
              }`}
            >
              <span
                className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-[13px] ${
                  stage.state === "complete" ? "bg-ink text-white" : "border border-line"
                }`}
              >
                {stage.state === "complete" ? "✓" : index + 1}
              </span>
              <span className="text-[13px] leading-5">{localize(stage.label, locale)}</span>
            </button>
          </li>
        ))}
      </ol>

      <div className="mt-6 flex flex-wrap gap-2">
        {SCOPE_FILTERS.map((key) => (
          <ToggleButton key={key} pressed={filter.scope === key} onClick={() => update({ scope: key })}>
            {t.portfolio.filters[key]}
          </ToggleButton>
        ))}
      </div>
      <label className="mt-3 flex min-h-[44px] items-center gap-3 text-[14px]">
        <input
          type="checkbox"
          checked={filter.hideDone}
          onChange={(event) => update({ hideDone: event.target.checked })}
          className="h-5 w-5"
        />
        {t.portfolio.hideCompleted}
      </label>
    </>
  );
}
