"use client";

import type { PortfolioStepDto, PortfolioWorkspaceDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorText } from "@/components/ui/error-text";
import { LoadError } from "@/components/ui/load-error";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { Toast } from "@/components/ui/toast";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { AddSchoolDialog } from "./add-school-dialog";
import { AddStepDialog } from "./add-step-dialog";
import { formatPortfolioDate, nextPortfolioStatus } from "./format";
import { usePortfolio, usePortfolioChange } from "./queries";
import { ReadinessHeading } from "./readiness-heading";
import { RemoveDialog, type Removal } from "./remove-dialog";
import { RenameDialog } from "./rename-dialog";
import { SchoolCard } from "./school-card";
import { StepCard } from "./step-card";
import { ALL_STEPS, filterSteps } from "./step-filter";
import { StepFilters } from "./step-filters";
import { useSave } from "./use-save";
import { useStepText } from "./use-step-text";

type OpenDialog = "school" | "step" | "rename" | Removal | null;

export function PortfolioWorkspace({ portfolioId }: { readonly portfolioId: string }) {
  const { t } = useLanguage();
  const { data: workspace, isError, refetch } = usePortfolio(portfolioId);

  if (isError) {
    return (
      <div className="page">
        <BackLink />
        <LoadError message={t.portfolio.error} onRetry={refetch} />
      </div>
    );
  }
  if (!workspace) {
    return (
      <div className="page">
        <h1 className="page-title">{t.portfolio.loading}</h1>
      </div>
    );
  }
  return <LoadedWorkspace workspace={workspace} />;
}

function BackLink() {
  const { t } = useLanguage();
  return (
    <Link href="/plan" className="touch inline-flex items-center text-[14px] text-mute">
      {t.portfolio.back}
    </Link>
  );
}

function LoadedWorkspace({ workspace }: { readonly workspace: PortfolioWorkspaceDto }) {
  const { t, locale } = useLanguage();
  const [dialog, setDialog] = useState<OpenDialog>(null);
  const portfolio = workspace.portfolio;
  const name = localize(portfolio.name, locale);

  return (
    <div className="page fade-up">
      <BackLink />
      <p className="mb-2 mt-4 text-[13px] text-mute">{t.portfolio.workspaceEyebrow}</p>
      <ReadinessHeading title={name} percent={portfolio.readiness_pct} />
      <div className="mt-4">
        <ProgressMeter value={portfolio.readiness_pct} label={name} />
      </div>
      <p className="mt-3 text-[13px] text-mute">
        {fill(t.portfolio.stepsDone, { done: portfolio.completed_count, total: portfolio.total_count })}
        {" · "}
        {t.portfolio.nextDeadline}: {formatPortfolioDate(portfolio.next_deadline, locale, t.portfolio.noDeadline)}
      </p>

      <StepList workspace={workspace} onDelete={setDialog} />

      <section className="mt-10">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight">{t.portfolio.schoolPicker}</h2>
          <Button variant="outline" onClick={() => setDialog("school")}>
            {t.portfolio.addSchool}
          </Button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {portfolio.schools.map((school) => (
            <SchoolCard
              key={school.id}
              school={school}
              onRemove={() =>
                setDialog({ kind: "school", id: school.id, name: localize(school.name, locale) })
              }
            />
          ))}
        </div>
      </section>

      <div className="mt-8 flex flex-wrap gap-2">
        <Button onClick={() => setDialog("step")}>{t.portfolio.addStep}</Button>
        <Button variant="secondary" onClick={() => setDialog("rename")}>
          {t.portfolio.editName}
        </Button>
        <Button variant="secondary" onClick={() => setDialog({ kind: "portfolio" })}>
          {t.portfolio.deletePortfolio}
        </Button>
      </div>

      <WorkspaceDialogs portfolio={portfolio} dialog={dialog} onClose={() => setDialog(null)} />
    </div>
  );
}

function StepList({
  workspace,
  onDelete,
}: {
  readonly workspace: PortfolioWorkspaceDto;
  readonly onDelete: (removal: Removal) => void;
}) {
  const { t, locale } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, save } = useSave();
  const { praise } = useStepText();
  const [filter, setFilter] = useState(ALL_STEPS);
  const [toast, setToast] = useState<string | null>(null);
  const [celebratedId, setCelebratedId] = useState<string | null>(null);
  const clearToast = useCallback(() => setToast(null), []);
  const steps = filterSteps(workspace.steps, filter);

  const cycle = async (step: PortfolioStepDto) => {
    const status = nextPortfolioStatus(step.status);
    const saved = await save(() =>
      changePortfolio((profile) =>
        api().updatePortfolioStep(workspace.portfolio.id, step.id, { ...profile, status }),
      ),
    );
    if (saved) {
      setToast(praise(saved, step.id));
      setCelebratedId(status === "done" ? step.id : null);
    }
  };

  return (
    <>
      <StepFilters stages={workspace.stages} filter={filter} onChange={setFilter} />
      <ErrorText className="mt-3">{error}</ErrorText>
      <Toast message={toast} onDone={clearToast} />
      <div className="mt-4 space-y-3">
        {steps.length === 0 ? <p className="text-[14px] text-mute">{t.portfolio.noSteps}</p> : null}
        {steps.map((step) => (
          <StepCard
            key={step.id}
            step={step}
            pending={pending}
            celebrating={celebratedId === step.id}
            onCycle={() => void cycle(step)}
            onDelete={() => onDelete({ kind: "step", id: step.id, name: localize(step.title, locale) })}
          />
        ))}
      </div>
    </>
  );
}

function WorkspaceDialogs({
  portfolio,
  dialog,
  onClose,
}: {
  readonly portfolio: PortfolioWorkspaceDto["portfolio"];
  readonly dialog: OpenDialog;
  readonly onClose: () => void;
}) {
  const { locale } = useLanguage();
  const removal = dialog !== null && typeof dialog === "object" ? dialog : null;
  return (
    <>
      {dialog === "school" ? <AddSchoolDialog portfolio={portfolio} onClose={onClose} /> : null}
      {/* Stays mounted, so that closing it by accident keeps the typed step. */}
      <AddStepDialog
        open={dialog === "step"}
        portfolioId={portfolio.id}
        schools={portfolio.schools}
        onClose={onClose}
      />
      {dialog === "rename" ? (
        <RenameDialog
          portfolioId={portfolio.id}
          currentName={localize(portfolio.name, locale)}
          onClose={onClose}
        />
      ) : null}
      {removal ? <RemoveDialog portfolioId={portfolio.id} target={removal} onClose={onClose} /> : null}
    </>
  );
}
