"use client";

import {
  PORTFOLIO_NAME_MAX_LENGTH,
  PORTFOLIO_SCHOOLS_MAX,
  type ApplicationPlanPathway,
  type PortfolioDashboardDto,
  type PortfolioMutationDto,
  type PortfolioQuickWinDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Dialog } from "@/components/dialog";
import { LoadError } from "@/components/load-error";
import { ProgressMeter } from "@/components/progress-meter";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { CourseRoadmapSection } from "./course-roadmap";
import { formatPortfolioDate } from "./format";

export function PortfolioDashboard() {
  const { t, locale } = useLanguage();
  const { user, ready, signedOut, openAuth } = useAuth();
  const userId = user?.id;
  const [dashboard, setDashboard] = useState<PortfolioDashboardDto | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [createError, setCreateError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [pending, setPending] = useState(false);
  const [burst, setBurst] = useState(false);
  const [name, setName] = useState("");
  const [pathway, setPathway] = useState<ApplicationPlanPathway>("ca_cc_transfer");
  const [entryTerm, setEntryTerm] = useState("Fall 2028");
  const [majorSlug, setMajorSlug] = useState("computer-science");
  const [ccId, setCcId] = useState("de-anza");
  const [selected, setSelected] = useState<string[]>([]);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 4200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (!ready) {
      return;
    }
    let cancelled = false;
    const load = async () => {
      try {
        const profileId = loadProfileId() ?? undefined;
        const loaded = await api().getPortfolios(profileId);
        if (cancelled) {
          return;
        }
        setDashboard(loaded);
        if (loaded.profile_id) {
          saveProfileId(loaded.profile_id);
        }
        const firstTerm = loaded.options.entry_terms[0];
        if (firstTerm) {
          setEntryTerm(firstTerm);
        }
        setLoadFailed(false);
      } catch {
        if (!cancelled) {
          setLoadFailed(true);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [ready, userId, loadAttempt]);

  const schoolChoices = useMemo(() => {
    return (dashboard?.options.schools ?? []).filter((school) => school.pathways.includes(pathway));
  }, [dashboard, pathway]);

  const remember = (next: PortfolioDashboardDto) => {
    setDashboard(next);
    if (next.profile_id) {
      saveProfileId(next.profile_id);
    }
  };

  const celebrate = (mutation: PortfolioMutationDto, quick: PortfolioQuickWinDto | null) => {
    remember(mutation.dashboard);
    if (mutation.unlocked_milestone_keys.length > 0) {
      const milestone = mutation.dashboard.milestones.find((item) =>
        mutation.unlocked_milestone_keys.includes(item.key),
      );
      if (milestone) {
        setToast(fill(t.portfolio.milestoneUnlocked, { name: localize(milestone.title, locale) }));
        setBurst(true);
        return;
      }
    }
    if (quick && mutation.workspace) {
      const step = mutation.workspace.steps.find((item) => item.id === quick.step_id);
      if (step?.status === "done") {
        setToast(
          step.schools_moved > 1
            ? fill(t.portfolio.niceShared, { count: step.schools_moved })
            : t.portfolio.niceOne,
        );
        setBurst(true);
      }
    }
  };

  const actOnQuickWin = async (quick: PortfolioQuickWinDto) => {
    if (!dashboard) {
      return;
    }
    const nextStatus = quick.action === "start" ? "in_progress" : "done";
    setPending(true);
    setSaveError(null);
    try {
      const profileId = dashboard.profile_id ?? loadProfileId() ?? undefined;
      const saved = await api().updatePortfolioStep(quick.portfolio_id, quick.step_id, {
        ...(profileId ? { profile_id: profileId } : {}),
        status: nextStatus,
      });
      celebrate(saved, quick);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const createPortfolio = async () => {
    if (!dashboard) {
      return;
    }
    if (!name.trim()) {
      setCreateError(t.portfolio.nameRequired);
      return;
    }
    if (selected.length < 1) {
      setCreateError(t.portfolio.schoolHint);
      return;
    }
    setPending(true);
    setCreateError(null);
    try {
      const profileId = dashboard.profile_id ?? loadProfileId() ?? undefined;
      const saved = await api().createPortfolio({
        ...(profileId ? { profile_id: profileId } : {}),
        name: name.trim(),
        pathway,
        entry_term: entryTerm,
        major_slug: majorSlug,
        school_ids: selected,
        ...(pathway === "ca_cc_transfer" ? { cc_id: ccId } : {}),
      });
      remember(saved.dashboard);
      setCreating(false);
      setName("");
      setSelected([]);
    } catch {
      setCreateError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  if (loadFailed) {
    return (
      <div className="page">
        <h1 className="page-title">{t.portfolio.title}</h1>
        <LoadError
          message={t.portfolio.error}
          onRetry={() => setLoadAttempt((attempt) => attempt + 1)}
        />
      </div>
    );
  }

  if (!dashboard) {
    return (
      <div className="page">
        <h1 className="page-title">{t.portfolio.title}</h1>
        <p className="mt-4 text-[15px] text-mute">{t.portfolio.loading}</p>
      </div>
    );
  }

  const quick = dashboard.quick_win;

  return (
    <div className={`page fade-up ${burst ? "celebrate" : ""}`} onAnimationEnd={() => setBurst(false)}>
      <p className="text-[13px] text-mute">{t.portfolio.heroEyebrow}</p>
      <div className="mt-3 flex flex-wrap items-end justify-between gap-3">
        <h1 className="page-title">{t.portfolio.title}</h1>
        <p className="text-[40px] font-semibold leading-none tracking-tight">
          {Math.round(dashboard.hero.readiness_pct)}
          <span className="text-[20px] text-mute">%</span>
        </p>
      </div>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.portfolio.subtitle}</p>

      <section className="mt-6 rounded-3xl border border-line bg-white p-5 md:p-6">
        <p className="inline-flex min-h-[32px] items-center rounded-full bg-ink px-3 text-[13px] text-white">
          {localize(dashboard.hero.stage, locale)}
        </p>
        <div className="mt-4">
          <ProgressMeter
            value={dashboard.hero.readiness_pct}
            label={fill(t.portfolio.readiness, { pct: Math.round(dashboard.hero.readiness_pct) })}
          />
        </div>
        <div className="mt-4 grid grid-cols-1 gap-2 text-[14px] min-[400px]:grid-cols-3">
          <p>
            {fill(t.portfolio.stepsDone, {
              done: dashboard.hero.steps_completed,
              total: dashboard.hero.steps_total,
            })}
          </p>
          <p>{fill(t.portfolio.streak, { count: dashboard.hero.streak_days })}</p>
          <p>
            {fill(t.portfolio.milestonesOf, {
              done: dashboard.hero.milestones_reached,
              total: dashboard.hero.milestones_total,
            })}
          </p>
        </div>
      </section>

      <section className={`mt-4 rounded-3xl border border-ink bg-white p-5 md:p-6 ${burst ? "celebrate" : ""}`}>
        <p className="text-[13px] font-medium">{t.portfolio.quickWinEyebrow}</p>
        {quick ? (
          <>
            <h2 className="mt-2 text-[22px] font-semibold tracking-tight">{localize(quick.title, locale)}</h2>
            <p className="mt-2 text-[14px] leading-6 text-mute">{localize(quick.tip, locale)}</p>
            <p className="mt-3 text-[13px] text-mute">
              {fill(t.portfolio.minutes, { count: quick.minutes })}
              {" · "}
              {quick.schools_moved === 1
                ? t.portfolio.schoolsMovedOne
                : fill(t.portfolio.schoolsMoved, { count: quick.schools_moved })}
              {" · "}
              {localize(quick.portfolio_name, locale)}
            </p>
            <button
              type="button"
              disabled={pending}
              onClick={() => void actOnQuickWin(quick)}
              className="touch mt-4 inline-flex items-center justify-center rounded-full bg-ink px-5 text-[15px] text-white disabled:opacity-60"
            >
              {quick.action === "start" ? t.portfolio.start : t.portfolio.markDone}
            </button>
          </>
        ) : (
          <p className="mt-2 text-[15px] leading-7">{t.portfolio.allCaughtUp}</p>
        )}
      </section>

      {saveError ? (
        <p className="mt-4 text-[14px]" role="alert">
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

      <section className="mt-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.portfoliosTitle}</h2>
          <button
            type="button"
            onClick={() => {
              setCreateError(null);
              setCreating(true);
            }}
            className="touch inline-flex items-center justify-center rounded-full border border-ink px-4 text-[14px]"
          >
            {t.portfolio.create}
          </button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {dashboard.portfolios.map((portfolio) => (
            <Link
              key={portfolio.id}
              href={`/plan/${portfolio.id}`}
              className="rounded-3xl border border-line bg-white p-5 transition hover:border-ink"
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
          ))}
        </div>
      </section>

      {dashboard.transfer ? (
        <div className="mt-4 rounded-3xl border border-line bg-white px-5 py-4">
          <p className="text-[14px] leading-6">{t.portfolio.transferBanner}</p>
          {dashboard.transfer.present && dashboard.transfer.transferable_units_completed != null ? (
            <p className="mt-2 text-[13px] text-mute">
              {dashboard.transfer.transferable_units_completed} / {dashboard.transfer.transferable_units_target ?? 60}
            </p>
          ) : null}
          <Link href="/transfer" className="touch mt-3 inline-flex items-center text-[14px] underline">
            {t.portfolio.transferLink}
          </Link>
        </div>
      ) : null}

      <section className="mt-10">
        <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.milestonesTitle}</h2>
        <ol className="mt-4 space-y-3">
          {dashboard.milestones.map((milestone, index) => (
            <li
              key={milestone.key}
              className={`rounded-3xl border bg-white p-5 ${milestone.unlocked ? "border-ink celebrate" : "border-line"}`}
            >
              <div className="flex items-start gap-3">
                <span
                  className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-[13px] ${
                    milestone.unlocked ? "bg-ink text-white" : "border border-line text-mute"
                  }`}
                  aria-hidden="true"
                >
                  {milestone.unlocked ? "✓" : index + 1}
                </span>
                <div>
                  <p className="text-[12px] text-mute">{milestone.unlocked ? t.portfolio.unlocked : t.portfolio.locked}</p>
                  <h3 className="mt-1 text-[16px] font-medium">{localize(milestone.title, locale)}</h3>
                  <p className="mt-1 text-[14px] leading-6 text-mute">{localize(milestone.detail, locale)}</p>
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {signedOut ? (
        <div className="mt-8 rounded-3xl border border-line bg-white px-5 py-4">
          <p className="text-[15px] leading-6">{t.portfolio.signInPrompt}</p>
          <button
            type="button"
            onClick={() => openAuth("signup")}
            className="touch mt-3 inline-flex items-center rounded-full bg-ink px-4 text-[14px] text-white"
          >
            {t.portfolio.signInAction}
          </button>
        </div>
      ) : null}

      <CourseRoadmapSection />

      <Dialog
        open={creating}
        title={t.portfolio.createTitle}
        onClose={() => setCreating(false)}
        error={createError}
      >
        <p className="text-[14px] leading-6 text-mute">{t.portfolio.createSubtitle}</p>
        <label className="mt-4 block text-[13px] text-mute">
          {t.portfolio.name}
          <input
            value={name}
            maxLength={PORTFOLIO_NAME_MAX_LENGTH}
            onChange={(event) => setName(event.target.value)}
            className="field mt-2"
          />
        </label>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="text-[13px] text-mute">
            {t.portfolio.pathway}
            <select
              value={pathway}
              onChange={(event) => {
                setPathway(event.target.value as ApplicationPlanPathway);
                setSelected([]);
              }}
              className="field mt-2"
            >
              <option value="ca_cc_transfer">{t.portfolio.caCcTransfer}</option>
              <option value="direct_undergrad">{t.portfolio.directUndergrad}</option>
            </select>
          </label>
          <label className="text-[13px] text-mute">
            {t.portfolio.term}
            <select value={entryTerm} onChange={(event) => setEntryTerm(event.target.value)} className="field mt-2">
              {dashboard.options.entry_terms.map((term) => (
                <option key={term} value={term}>
                  {term}
                </option>
              ))}
            </select>
          </label>
        </div>
        <label className="mt-3 block text-[13px] text-mute">
          {t.portfolio.major}
          <select value={majorSlug} onChange={(event) => setMajorSlug(event.target.value)} className="field mt-2">
            {dashboard.options.majors.map((major) => (
              <option key={major.slug} value={major.slug}>
                {localize(major.name, locale)}
              </option>
            ))}
          </select>
        </label>
        {pathway === "ca_cc_transfer" ? (
          <label className="mt-3 block text-[13px] text-mute">
            {t.portfolio.college}
            <select value={ccId} onChange={(event) => setCcId(event.target.value)} className="field mt-2">
              {dashboard.options.community_colleges.map((college) => (
                <option key={college.id} value={college.id}>
                  {localize(college.name, locale)}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        <fieldset className="mt-4">
          <legend className="text-[13px] text-mute">{t.portfolio.schoolPicker}</legend>
          <p className="mt-1 text-[12px] text-mute">{t.portfolio.schoolHint}</p>
          <div className="mt-2 grid gap-2">
            {schoolChoices.map((school) => {
              const checked = selected.includes(school.id);
              return (
                <label key={school.id} className="flex min-h-[44px] items-center gap-3 rounded-2xl border border-line px-3">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() =>
                      setSelected((current) =>
                        checked ? current.filter((id) => id !== school.id) : [...current, school.id].slice(0, PORTFOLIO_SCHOOLS_MAX),
                      )
                    }
                  />
                  <span className="text-[14px]">{localize(school.name, locale)}</span>
                </label>
              );
            })}
          </div>
        </fieldset>
        <button
          type="button"
          disabled={pending}
          onClick={() => void createPortfolio()}
          className="touch mt-4 inline-flex w-full items-center justify-center rounded-full bg-ink text-[15px] text-white disabled:opacity-60"
        >
          {t.portfolio.generate}
        </button>
      </Dialog>
    </div>
  );
}
