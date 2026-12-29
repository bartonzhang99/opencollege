"use client";

import {
  PORTFOLIO_NAME_MAX_LENGTH,
  PORTFOLIO_STEP_TITLE_MAX_LENGTH,
  type PortfolioStepDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useMemo, useState } from "react";
import { Button, buttonClass } from "@/components/ui/button";
import { Card, cardClass } from "@/components/ui/card";
import { ConfirmDialog, Dialog } from "@/components/ui/dialog";
import { ErrorText } from "@/components/ui/error-text";
import { Field } from "@/components/ui/field";
import { LoadError } from "@/components/ui/load-error";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { Toast } from "@/components/ui/toast";
import { ToggleButton } from "@/components/ui/toggle-button";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { formatPortfolioDate, nextPortfolioStatus } from "./format";
import { usePortfolio, usePortfolioChange, usePortfolios } from "./queries";

type FilterKey = "all" | "shared" | "school" | "submission";

type Removal =
  | { readonly kind: "portfolio" }
  | { readonly kind: "school" | "step"; readonly id: string; readonly name: string };

type OpenDialog = "school" | "step" | "rename" | Removal | null;

export function PortfolioWorkspace({ portfolioId }: { readonly portfolioId: string }) {
  const { t, locale } = useLanguage();
  const router = useRouter();
  const { data: workspace, isError, refetch } = usePortfolio(portfolioId);
  const changePortfolio = usePortfolioChange();
  const [saveError, setSaveError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey>("all");
  const [stageFilter, setStageFilter] = useState<PortfolioStepDto["stage"] | null>(null);
  const [hideDone, setHideDone] = useState(false);
  const [pending, setPending] = useState(false);
  const [burstId, setBurstId] = useState<string | null>(null);
  const [dialog, setDialog] = useState<OpenDialog>(null);
  const [schoolId, setSchoolId] = useState("");
  const [stepTitle, setStepTitle] = useState("");
  const [stepScope, setStepScope] = useState<"shared" | "school" | "submission">("shared");
  const [stepSchoolId, setStepSchoolId] = useState("");
  const [name, setName] = useState("");

  const clearToast = useCallback(() => setToast(null), []);

  const visibleSteps = useMemo(() => {
    const steps = workspace?.steps ?? [];
    return steps.filter((step) => {
      if (hideDone && step.status === "done") {
        return false;
      }
      if (stageFilter && step.stage !== stageFilter) {
        return false;
      }
      if (filter === "shared") {
        return step.scope === "shared";
      }
      if (filter === "school") {
        return step.scope === "school";
      }
      if (filter === "submission") {
        return step.scope === "submission" || step.stage === "submit";
      }
      return true;
    });
  }, [workspace, filter, hideDone, stageFilter]);

  const removal = dialog !== null && typeof dialog === "object" ? dialog : null;

  const openDialog = (next: OpenDialog) => {
    setSaveError(null);
    setDialog(next);
  };
  const closeDialog = () => openDialog(null);

  const cycle = async (step: PortfolioStepDto) => {
    const nextStatus = nextPortfolioStatus(step.status);
    setPending(true);
    setSaveError(null);
    try {
      const saved = await changePortfolio((profile) =>
        api().updatePortfolioStep(portfolioId, step.id, { ...profile, status: nextStatus }),
      );
      const milestone = saved.unlocked_milestone_keys[0]
        ? saved.dashboard.milestones.find((item) => item.key === saved.unlocked_milestone_keys[0])
        : undefined;
      if (nextStatus === "done") {
        const praise =
          step.schools_moved > 1
            ? fill(t.portfolio.niceShared, { count: step.schools_moved })
            : t.portfolio.niceOne;
        setToast(
          milestone
            ? fill(t.portfolio.milestoneUnlocked, { name: localize(milestone.title, locale) })
            : praise,
        );
        setBurstId(step.id);
      } else {
        setToast(null);
        setBurstId(null);
      }
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const addSchool = async () => {
    if (!schoolId) {
      return;
    }
    setPending(true);
    setSaveError(null);
    try {
      await changePortfolio((profile) =>
        api().addPortfolioSchool(portfolioId, { ...profile, school_id: schoolId }),
      );
      setDialog(null);
      setSchoolId("");
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const addStep = async () => {
    const title = stepTitle.trim();
    if (!title) {
      return;
    }
    setPending(true);
    setSaveError(null);
    try {
      await changePortfolio((profile) =>
        api().createPortfolioStep(portfolioId, {
          ...profile,
          title,
          scope: stepScope,
          stage: stepScope === "submission" ? "submit" : stepScope === "school" ? "specifics" : "materials",
          minutes: 20,
          ...(stepScope === "school" && stepSchoolId ? { school_id: stepSchoolId } : {}),
        }),
      );
      setStepTitle("");
      setDialog(null);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const remove = async (target: Removal) => {
    setPending(true);
    setSaveError(null);
    try {
      await changePortfolio(({ profile_id: profileId }) => {
        if (target.kind === "portfolio") {
          return api().deletePortfolio(portfolioId, profileId);
        }
        return target.kind === "school"
          ? api().removePortfolioSchool(portfolioId, target.id, profileId)
          : api().deletePortfolioStep(portfolioId, target.id, profileId);
      });
      if (target.kind === "portfolio") {
        router.push("/plan");
        return;
      }
      setDialog(null);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const removalText = (target: Removal) => {
    if (target.kind === "portfolio") {
      return {
        title: t.portfolio.deletePortfolio,
        message: t.portfolio.confirmDelete,
        confirmLabel: t.portfolio.deletePortfolio,
      };
    }
    const isSchool = target.kind === "school";
    const label = isSchool ? t.portfolio.removeSchool : t.portfolio.deleteStep;
    const message = isSchool ? t.portfolio.confirmRemoveSchool : t.portfolio.confirmDeleteStep;
    return { title: label, message: fill(message, { name: target.name }), confirmLabel: label };
  };

  const rename = async () => {
    const next = name.trim();
    if (!next) {
      return;
    }
    setPending(true);
    setSaveError(null);
    try {
      await changePortfolio((profile) => api().renamePortfolio(portfolioId, { ...profile, name: next }));
      setDialog(null);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  if (isError) {
    return (
      <div className="page">
        <Link href="/plan" className="touch inline-flex items-center text-[14px] text-mute">
          {t.portfolio.back}
        </Link>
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

  const portfolio = workspace.portfolio;

  return (
    <div className="page fade-up">
      <Link href="/plan" className="touch inline-flex items-center text-[14px] text-mute">
        {t.portfolio.back}
      </Link>
      <p className="mt-4 text-[13px] text-mute">{t.portfolio.workspaceEyebrow}</p>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
        <h1 className="page-title">{localize(portfolio.name, locale)}</h1>
        <p className="text-[40px] font-semibold leading-none tracking-tight">
          {Math.round(portfolio.readiness_pct)}
          <span className="text-[20px] text-mute">%</span>
        </p>
      </div>
      <div className="mt-4">
        <ProgressMeter value={portfolio.readiness_pct} label={localize(portfolio.name, locale)} />
      </div>
      <p className="mt-3 text-[13px] text-mute">
        {fill(t.portfolio.stepsDone, { done: portfolio.completed_count, total: portfolio.total_count })}
        {" · "}
        {t.portfolio.nextDeadline}: {formatPortfolioDate(portfolio.next_deadline, locale, t.portfolio.noDeadline)}
      </p>

      <ol className="mt-6 grid grid-cols-2 gap-2 lg:grid-cols-4" aria-label={t.portfolio.workspaceEyebrow}>
        {workspace.stages.map((stage, index) => (
          <li key={stage.key}>
            <button
              type="button"
              aria-pressed={stageFilter === stage.key}
              onClick={() => setStageFilter((current) => (current === stage.key ? null : stage.key))}
              className={`flex min-h-[44px] w-full items-center gap-2 rounded-2xl border bg-white px-3 py-3 text-left ${
                stageFilter === stage.key || (stageFilter === null && stage.state === "current")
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
        {(["all", "shared", "school", "submission"] as const).map((key) => (
          <ToggleButton key={key} pressed={filter === key} onClick={() => setFilter(key)}>
            {t.portfolio.filters[key]}
          </ToggleButton>
        ))}
      </div>
      <label className="mt-3 flex min-h-[44px] items-center gap-3 text-[14px]">
        <input
          type="checkbox"
          checked={hideDone}
          onChange={(event) => setHideDone(event.target.checked)}
          className="h-5 w-5"
        />
        {t.portfolio.hideCompleted}
      </label>

      <ErrorText className="mt-3">{dialog ? null : saveError}</ErrorText>
      <Toast message={toast} onDone={clearToast} />

      <div className="mt-4 space-y-3">
        {visibleSteps.length === 0 ? <p className="text-[14px] text-mute">{t.portfolio.noSteps}</p> : null}
        {visibleSteps.map((step) => (
          <article
            key={step.id}
            className={cardClass({
              padding: "compact",
              className: burstId === step.id ? "celebrate" : "",
            })}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-[12px] text-mute">
                  {step.scope === "shared"
                    ? t.portfolio.scopeShared
                    : step.scope === "school"
                      ? t.portfolio.scopeSchool
                      : t.portfolio.scopeSubmission}
                  {step.school_name ? ` · ${localize(step.school_name, locale)}` : ""}
                </p>
                <h2 className="mt-1 text-[17px] font-medium leading-6">{localize(step.title, locale)}</h2>
                <p className="mt-2 text-[14px] leading-6 text-mute">{localize(step.tip, locale)}</p>
                <p className="mt-2 text-[13px] text-mute">
                  {fill(t.portfolio.minutes, { count: step.minutes })}
                  {" · "}
                  {step.schools_moved === 1
                    ? t.portfolio.schoolsMovedOne
                    : fill(t.portfolio.schoolsMoved, { count: step.schools_moved })}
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
                onClick={() => void cycle(step)}
                // Not Button, which would dim every step in the list during each save.
                className={buttonClass({
                  variant: step.status === "done" ? "primary" : "outline",
                  className: "shrink-0",
                })}
              >
                {step.status === "done"
                  ? t.portfolio.statusDone
                  : step.status === "in_progress"
                    ? t.portfolio.statusInProgress
                    : t.portfolio.statusUpNext}
              </button>
            </div>
            {step.is_custom ? (
              <Button
                variant="text"
                onClick={() => openDialog({ kind: "step", id: step.id, name: localize(step.title, locale) })}
                className="mt-2"
              >
                {t.portfolio.deleteStep}
              </Button>
            ) : null}
          </article>
        ))}
      </div>

      <section className="mt-10">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight">{t.portfolio.schoolPicker}</h2>
          <Button variant="outline" onClick={() => openDialog("school")}>
            {t.portfolio.addSchool}
          </Button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {portfolio.schools.map((school) => (
            <Card as="article" key={school.id}>
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-[16px] font-medium">{localize(school.name, locale)}</h3>
                <span className="text-[13px] text-mute">{Math.round(school.readiness_pct)}%</span>
              </div>
              <p className="mt-1 text-[12px] text-mute">
                {school.tier === "reach"
                  ? t.portfolio.tierReach
                  : school.tier === "safety"
                    ? t.portfolio.tierSafety
                    : t.portfolio.tierMatch}
                {school.tag_participates ? ` · ${localize(school.highlight, locale)}` : ""}
              </p>
              <div className="mt-3">
                <ProgressMeter value={school.readiness_pct} label={localize(school.name, locale)} />
              </div>
              <p className="mt-3 text-[13px] text-mute">{localize(school.status, locale)}</p>
              <p className="mt-1 text-[13px] text-mute">
                {t.portfolio.nextDeadline}: {formatPortfolioDate(school.deadline, locale, t.portfolio.noDeadline)}
              </p>
              <Button
                variant="text"
                onClick={() => openDialog({ kind: "school", id: school.id, name: localize(school.name, locale) })}
                className="mt-2"
              >
                {t.portfolio.removeSchool}
              </Button>
            </Card>
          ))}
        </div>
      </section>

      <div className="mt-8 flex flex-wrap gap-2">
        <Button onClick={() => openDialog("step")}>{t.portfolio.addStep}</Button>
        <Button
          variant="secondary"
          onClick={() => {
            setName(localize(portfolio.name, locale));
            openDialog("rename");
          }}
        >
          {t.portfolio.editName}
        </Button>
        <Button variant="secondary" onClick={() => openDialog({ kind: "portfolio" })}>
          {t.portfolio.deletePortfolio}
        </Button>
      </div>

      <Dialog open={dialog === "school"} title={t.portfolio.addSchool} onClose={closeDialog} error={saveError}>
        <SchoolPicker pathway={portfolio.pathway} value={schoolId} onChange={setSchoolId} taken={portfolio.schools.map((school) => school.id)} />
        <Button size="lg" disabled={pending || !schoolId} onClick={() => void addSchool()} className="mt-4 w-full">
          {t.portfolio.add}
        </Button>
      </Dialog>

      <Dialog open={dialog === "step"} title={t.portfolio.addStep} onClose={closeDialog} error={saveError}>
        <Field label={t.portfolio.stepTitle}>
          {(control) => (
            <input
              {...control}
              value={stepTitle}
              maxLength={PORTFOLIO_STEP_TITLE_MAX_LENGTH}
              onChange={(event) => setStepTitle(event.target.value)}
             
            />
          )}
        </Field>
        <Field label={t.portfolio.filters.all} className="mt-3">
          {(control) => (
            <select
              {...control}
              value={stepScope}
              onChange={(event) => setStepScope(event.target.value as typeof stepScope)}
             
            >
              <option value="shared">{t.portfolio.scopeShared}</option>
              <option value="school">{t.portfolio.scopeSchool}</option>
              <option value="submission">{t.portfolio.scopeSubmission}</option>
            </select>
          )}
        </Field>
        {stepScope === "school" ? (
          <Field label={t.portfolio.schoolPicker} className="mt-3">
            {(control) => (
              <select {...control} value={stepSchoolId} onChange={(event) => setStepSchoolId(event.target.value)}>
                <option value="">{t.portfolio.schoolPicker}</option>
                {portfolio.schools.map((school) => (
                  <option key={school.id} value={school.id}>
                    {localize(school.name, locale)}
                  </option>
                ))}
              </select>
            )}
          </Field>
        ) : null}
        <Button size="lg" disabled={pending} onClick={() => void addStep()} className="mt-4 w-full">
          {t.portfolio.add}
        </Button>
      </Dialog>

      <Dialog open={dialog === "rename"} title={t.portfolio.editName} onClose={closeDialog} error={saveError}>
        <Field label={t.portfolio.name}>
          {(control) => (
            <input
              {...control}
              value={name}
              maxLength={PORTFOLIO_NAME_MAX_LENGTH}
              onChange={(event) => setName(event.target.value)}
             
            />
          )}
        </Field>
        <Button size="lg" disabled={pending} onClick={() => void rename()} className="mt-4 w-full">
          {t.portfolio.save}
        </Button>
      </Dialog>

      {removal ? (
        <ConfirmDialog
          {...removalText(removal)}
          pending={pending}
          error={saveError}
          onConfirm={() => void remove(removal)}
          onClose={closeDialog}
        />
      ) : null}
    </div>
  );
}

function SchoolPicker({
  pathway,
  value,
  onChange,
  taken,
}: {
  readonly pathway: "direct_undergrad" | "ca_cc_transfer";
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly taken: readonly string[];
}) {
  const { locale, t } = useLanguage();
  const { data: dashboard, isError, refetch } = usePortfolios();
  const schools = (dashboard?.options.schools ?? []).filter(
    (school) => school.pathways.includes(pathway) && !taken.includes(school.id),
  );

  if (isError) {
    return <LoadError onRetry={refetch} />;
  }

  return (
    <Field label={t.portfolio.schoolPicker}>
      {(control) => (
        <select {...control} value={value} onChange={(event) => onChange(event.target.value)}>
          <option value="">{t.portfolio.schoolPicker}</option>
          {schools.map((school) => (
            <option key={school.id} value={school.id}>
              {localize(school.name, locale)}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}
