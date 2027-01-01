import type { PortfolioStepDto } from "@opencollege/api-client";

export const SCOPE_FILTERS = ["all", "shared", "school", "submission"] as const;

export type StepFilter = {
  readonly scope: (typeof SCOPE_FILTERS)[number];
  readonly stage: PortfolioStepDto["stage"] | null;
  readonly hideDone: boolean;
};

export const ALL_STEPS: StepFilter = { scope: "all", stage: null, hideDone: false };

function matchesScope(step: Pick<PortfolioStepDto, "scope" | "stage">, scope: StepFilter["scope"]): boolean {
  if (scope === "all") {
    return true;
  }
  // The submission filter also shows shared and school steps that belong to submitting.
  return step.scope === scope || (scope === "submission" && step.stage === "submit");
}

export function filterSteps<Step extends Pick<PortfolioStepDto, "scope" | "stage" | "status">>(
  steps: readonly Step[],
  { scope, stage, hideDone }: StepFilter,
): Step[] {
  return steps.filter(
    (step) =>
      matchesScope(step, scope) &&
      (stage === null || step.stage === stage) &&
      !(hideDone && step.status === "done"),
  );
}
