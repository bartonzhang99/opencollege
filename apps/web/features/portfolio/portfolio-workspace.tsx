"use client";

import type { PortfolioStepDto, PortfolioWorkspaceDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { Dialog, ProgressMeter } from "./dialog";
import { fill, formatPortfolioDate, nextPortfolioStatus } from "./format";

type FilterKey = "all" | "shared" | "school" | "submission";

export function PortfolioWorkspace({ portfolioId }: { readonly portfolioId: string }) {
  const { t, locale } = useLanguage();
  const { user } = useAuth();
  const [workspace, setWorkspace] = useState<PortfolioWorkspaceDto | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey>("all");
  const [stageFilter, setStageFilter] = useState<PortfolioStepDto["stage"] | null>(null);
  const [hideDone, setHideDone] = useState(false);
  const [pending, setPending] = useState(false);
  const [burstId, setBurstId] = useState<string | null>(null);
  const [addingSchool, setAddingSchool] = useState(false);
  const [addingStep, setAddingStep] = useState(false);
  const [renaming, setRenaming] = useState(false);
  const [schoolId, setSchoolId] = useState("");
  const [stepTitle, setStepTitle] = useState("");
  const [stepScope, setStepScope] = useState<"shared" | "school" | "submission">("shared");
  const [stepSchoolId, setStepSchoolId] = useState("");
  const [name, setName] = useState("");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const profileId = loadProfileId() ?? undefined;
        const loaded = await api().getPortfolio(portfolioId, profileId);
        if (cancelled) {
          return;
        }
        setWorkspace(loaded);
        saveProfileId(loaded.profile_id);
        setName(localize(loaded.portfolio.name, locale));
        setError(null);
      } catch {
        if (!cancelled) {
          setError(t.portfolio.error);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [portfolioId, t.portfolio.error, user, locale]);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 4200);
    return () => window.clearTimeout(timer);
  }, [toast]);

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

  const applyWorkspace = (next: PortfolioWorkspaceDto | null, milestoneName?: string) => {
    if (!next) {
      return;
    }
    setWorkspace(next);
    saveProfileId(next.profile_id);
    if (milestoneName) {
      setToast(fill(t.portfolio.milestoneUnlocked, { name: milestoneName }));
    }
  };

  const profilePayload = () => {
    const profileId = workspace?.profile_id ?? loadProfileId() ?? undefined;
    return profileId ? { profile_id: profileId } : {};
  };

  const cycle = async (step: PortfolioStepDto) => {
    const nextStatus = nextPortfolioStatus(step.status);
    setPending(true);
    setSaveError(null);
    try {
      const saved = await api().updatePortfolioStep(portfolioId, step.id, {
        ...profilePayload(),
        status: nextStatus,
      });
      const milestone = saved.unlocked_milestone_keys[0]
        ? saved.dashboard.milestones.find((item) => item.key === saved.unlocked_milestone_keys[0])
        : undefined;
      applyWorkspace(
        saved.workspace,
        milestone ? localize(milestone.title, locale) : undefined,
      );
      if (nextStatus === "done") {
        if (!milestone) {
          setToast(
            step.schools_moved > 1
              ? fill(t.portfolio.niceShared, { count: step.schools_moved })
              : t.portfolio.niceOne,
          );
        }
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
      const saved = await api().addPortfolioSchool(portfolioId, { ...profilePayload(), school_id: schoolId });
      applyWorkspace(saved.workspace);
      setAddingSchool(false);
      setSchoolId("");
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const removeSchool = async (id: string) => {
    setPending(true);
    setSaveError(null);
    try {
      const saved = await api().removePortfolioSchool(portfolioId, id, workspace?.profile_id);
      applyWorkspace(saved.workspace);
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
      const saved = await api().createPortfolioStep(portfolioId, {
        ...profilePayload(),
        title,
        scope: stepScope,
        stage: stepScope === "submission" ? "submit" : stepScope === "school" ? "specifics" : "materials",
        minutes: 20,
        ...(stepScope === "school" && stepSchoolId ? { school_id: stepSchoolId } : {}),
      });
      applyWorkspace(saved.workspace);
      setStepTitle("");
      setAddingStep(false);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const removeStep = async (stepId: string) => {
    setPending(true);
    try {
      const saved = await api().deletePortfolioStep(portfolioId, stepId, workspace?.profile_id);
      applyWorkspace(saved.workspace);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const rename = async () => {
    const next = name.trim();
    if (!next) {
      return;
    }
    setPending(true);
    try {
      const saved = await api().renamePortfolio(portfolioId, { ...profilePayload(), name: next });
      applyWorkspace(saved.workspace);
      setRenaming(false);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const removePortfolio = async () => {
    setPending(true);
    try {
      await api().deletePortfolio(portfolioId, workspace?.profile_id);
      window.location.assign("/plan");
    } catch {
      setSaveError(t.portfolio.saveError);
      setPending(false);
    }
  };

  if (error) {
    return (
      <div className="page">
        <Link href="/plan" className="touch inline-flex items-center text-[14px] text-mute">
          {t.portfolio.back}
        </Link>
        <p className="mt-4 text-[15px]" role="alert">
          {error}
        </p>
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
          <button
            key={key}
            type="button"
            aria-pressed={filter === key}
            onClick={() => setFilter(key)}
            className={`touch shrink-0 rounded-full px-4 text-[14px] ${
              filter === key ? "bg-ink text-white" : "border border-line bg-white"
            }`}
          >
            {t.portfolio.filters[key]}
          </button>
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

      {saveError ? (
        <p className="mt-3 text-[14px]" role="alert">
          {saveError}
        </p>
      ) : null}
      {toast ? (
        <p
          className="fixed inset-x-4 bottom-[calc(var(--tabbar-h)+var(--safe-bottom)+12px)] z-30 mx-auto max-w-lg rounded-2xl bg-ink px-4 py-3 text-center text-[14px] text-white lg:bottom-6"
          role="status"
        >
          {toast}
        </p>
      ) : null}

      <div className="mt-4 space-y-3">
        {visibleSteps.length === 0 ? <p className="text-[14px] text-mute">{t.portfolio.noSteps}</p> : null}
        {visibleSteps.map((step) => (
          <article
            key={step.id}
            className={`rounded-3xl border border-line bg-white p-4 md:p-5 ${burstId === step.id ? "celebrate" : ""}`}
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
                className={`touch shrink-0 rounded-full px-4 text-[14px] ${
                  step.status === "done" ? "bg-ink text-white" : "border border-ink bg-white"
                }`}
              >
                {step.status === "done"
                  ? t.portfolio.statusDone
                  : step.status === "in_progress"
                    ? t.portfolio.statusInProgress
                    : t.portfolio.statusUpNext}
              </button>
            </div>
            {step.is_custom ? (
              <button
                type="button"
                onClick={() => void removeStep(step.id)}
                className="touch mt-2 text-[13px] text-mute underline"
              >
                {t.portfolio.deleteStep}
              </button>
            ) : null}
          </article>
        ))}
      </div>

      <section className="mt-10">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight">{t.portfolio.schoolPicker}</h2>
          <button
            type="button"
            onClick={() => setAddingSchool(true)}
            className="touch rounded-full border border-ink px-4 text-[14px]"
          >
            {t.portfolio.addSchool}
          </button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {portfolio.schools.map((school) => (
            <article key={school.id} className="rounded-3xl border border-line bg-white p-5">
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
              <button
                type="button"
                onClick={() => void removeSchool(school.id)}
                className="touch mt-2 text-[13px] text-mute underline"
              >
                {t.portfolio.removeSchool}
              </button>
            </article>
          ))}
        </div>
      </section>

      <div className="mt-8 flex flex-wrap gap-2">
        <button type="button" onClick={() => setAddingStep(true)} className="touch rounded-full bg-ink px-4 text-[14px] text-white">
          {t.portfolio.addStep}
        </button>
        <button type="button" onClick={() => setRenaming(true)} className="touch rounded-full border border-line px-4 text-[14px]">
          {t.portfolio.editName}
        </button>
        <button type="button" onClick={() => void removePortfolio()} className="touch rounded-full border border-line px-4 text-[14px] text-mute">
          {t.portfolio.deletePortfolio}
        </button>
      </div>

      <Dialog open={addingSchool} title={t.portfolio.addSchool} closeLabel={t.portfolio.close} onClose={() => setAddingSchool(false)}>
        <SchoolPicker pathway={portfolio.pathway} value={schoolId} onChange={setSchoolId} taken={portfolio.schools.map((school) => school.id)} />
        <button type="button" disabled={pending || !schoolId} onClick={() => void addSchool()} className="touch mt-4 w-full rounded-full bg-ink text-[15px] text-white disabled:opacity-60">
          {t.portfolio.add}
        </button>
      </Dialog>

      <Dialog open={addingStep} title={t.portfolio.addStep} closeLabel={t.portfolio.close} onClose={() => setAddingStep(false)}>
        <label className="block text-[13px] text-mute">
          {t.portfolio.stepTitle}
          <input value={stepTitle} onChange={(event) => setStepTitle(event.target.value)} className="field mt-2" />
        </label>
        <label className="mt-3 block text-[13px] text-mute">
          {t.portfolio.filters.all}
          <select
            value={stepScope}
            onChange={(event) => setStepScope(event.target.value as typeof stepScope)}
            className="field mt-2"
          >
            <option value="shared">{t.portfolio.scopeShared}</option>
            <option value="school">{t.portfolio.scopeSchool}</option>
            <option value="submission">{t.portfolio.scopeSubmission}</option>
          </select>
        </label>
        {stepScope === "school" ? (
          <label className="mt-3 block text-[13px] text-mute">
            {t.portfolio.schoolPicker}
            <select value={stepSchoolId} onChange={(event) => setStepSchoolId(event.target.value)} className="field mt-2">
              <option value="">{t.portfolio.schoolPicker}</option>
              {portfolio.schools.map((school) => (
                <option key={school.id} value={school.id}>
                  {localize(school.name, locale)}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        <button type="button" disabled={pending} onClick={() => void addStep()} className="touch mt-4 w-full rounded-full bg-ink text-[15px] text-white">
          {t.portfolio.add}
        </button>
      </Dialog>

      <Dialog open={renaming} title={t.portfolio.editName} closeLabel={t.portfolio.close} onClose={() => setRenaming(false)}>
        <label className="block text-[13px] text-mute">
          {t.portfolio.name}
          <input value={name} onChange={(event) => setName(event.target.value)} className="field mt-2" />
        </label>
        <button type="button" disabled={pending} onClick={() => void rename()} className="touch mt-4 w-full rounded-full bg-ink text-[15px] text-white">
          {t.portfolio.save}
        </button>
      </Dialog>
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
  const takenKey = taken.join(",");
  const [schools, setSchools] = useState<Array<{ id: string; name: string }>>([]);

  useEffect(() => {
    let cancelled = false;
    const blocked = new Set(takenKey.split(",").filter(Boolean));
    const profileId = loadProfileId() ?? undefined;
    api()
      .getPortfolios(profileId)
      .then((dashboard) => {
        if (cancelled) {
          return;
        }
        setSchools(
          dashboard.options.schools
            .filter((school) => school.pathways.includes(pathway) && !blocked.has(school.id))
            .map((school) => ({ id: school.id, name: localize(school.name, locale) })),
        );
      })
      .catch(() => {
        if (!cancelled) {
          setSchools([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [pathway, takenKey, locale]);

  return (
    <label className="block text-[13px] text-mute">
      {t.portfolio.schoolPicker}
      <select value={value} onChange={(event) => onChange(event.target.value)} className="field mt-2">
        <option value="">{t.portfolio.schoolPicker}</option>
        {schools.map((school) => (
          <option key={school.id} value={school.id}>
            {school.name}
          </option>
        ))}
      </select>
    </label>
  );
}
