"use client";

import {
  PORTFOLIO_NAME_MAX_LENGTH,
  PORTFOLIO_SCHOOLS_MAX,
  type ApplicationPlanPathway,
  type PortfolioMutationDto,
  type PortfolioQuickWinDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useCallback, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, cardClass } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { ErrorText } from "@/components/ui/error-text";
import { Field } from "@/components/ui/field";
import { LoadError } from "@/components/ui/load-error";
import { ProgressMeter } from "@/components/ui/progress-meter";
import { Toast } from "@/components/ui/toast";
import { SignInPrompt } from "@/features/auth/sign-in-prompt";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { CourseRoadmapSection } from "./course-roadmap";
import { formatPortfolioDate } from "./format";
import { usePortfolioChange, usePortfolios } from "./queries";

export function PortfolioDashboard() {
  const { t, locale } = useLanguage();
  const { data: dashboard, isError, refetch } = usePortfolios();
  const changePortfolio = usePortfolioChange();
  const [saveError, setSaveError] = useState<string | null>(null);
  const [createError, setCreateError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [pending, setPending] = useState(false);
  const [burst, setBurst] = useState(false);
  const [name, setName] = useState("");
  const [pathway, setPathway] = useState<ApplicationPlanPathway>("ca_cc_transfer");
  const [entryTerm, setEntryTerm] = useState("");
  const [majorSlug, setMajorSlug] = useState("computer-science");
  const [ccId, setCcId] = useState("de-anza");
  const [selected, setSelected] = useState<string[]>([]);

  const clearToast = useCallback(() => setToast(null), []);

  const schoolChoices = useMemo(() => {
    return (dashboard?.options.schools ?? []).filter((school) => school.pathways.includes(pathway));
  }, [dashboard, pathway]);

  const celebrate = (mutation: PortfolioMutationDto, quick: PortfolioQuickWinDto | null) => {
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

  const chosenTerm = entryTerm || (dashboard?.options.entry_terms[0] ?? "");

  const actOnQuickWin = async (quick: PortfolioQuickWinDto) => {
    const nextStatus = quick.action === "start" ? "in_progress" : "done";
    setPending(true);
    setSaveError(null);
    try {
      const saved = await changePortfolio((profile) =>
        api().updatePortfolioStep(quick.portfolio_id, quick.step_id, { ...profile, status: nextStatus }),
      );
      celebrate(saved, quick);
    } catch {
      setSaveError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  const createPortfolio = async () => {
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
      await changePortfolio((profile) =>
        api().createPortfolio({
          ...profile,
          name: name.trim(),
          pathway,
          entry_term: chosenTerm,
          major_slug: majorSlug,
          school_ids: selected,
          ...(pathway === "ca_cc_transfer" ? { cc_id: ccId } : {}),
        }),
      );
      setCreating(false);
      setName("");
      setSelected([]);
    } catch {
      setCreateError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  if (isError) {
    return (
      <div className="page">
        <h1 className="page-title">{t.portfolio.title}</h1>
        <LoadError message={t.portfolio.error} onRetry={refetch} />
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

      <section className={cardClass({ padding: "large", className: "mt-6" })}>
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

      <section className={cardClass({
          padding: "large",
          highlighted: true,
          className: burst ? "mt-4 celebrate" : "mt-4",
        })}>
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
            <Button size="lg" disabled={pending} onClick={() => void actOnQuickWin(quick)} className="mt-4">
              {quick.action === "start" ? t.portfolio.start : t.portfolio.markDone}
            </Button>
          </>
        ) : (
          <p className="mt-2 text-[15px] leading-7">{t.portfolio.allCaughtUp}</p>
        )}
      </section>

      <ErrorText className="mt-4">{saveError}</ErrorText>
      <Toast message={toast} onDone={clearToast} />

      <section className="mt-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.portfoliosTitle}</h2>
          <Button
            variant="outline"
            onClick={() => {
              setCreateError(null);
              setCreating(true);
            }}
          >
            {t.portfolio.create}
          </Button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {dashboard.portfolios.map((portfolio) => (
            <Link
              key={portfolio.id}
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
          ))}
        </div>
      </section>

      {dashboard.transfer ? (
        <Card padding="compact" className="mt-4">
          <p className="text-[14px] leading-6">{t.portfolio.transferBanner}</p>
          {dashboard.transfer.present && dashboard.transfer.transferable_units_completed != null ? (
            <p className="mt-2 text-[13px] text-mute">
              {dashboard.transfer.transferable_units_completed} / {dashboard.transfer.transferable_units_target ?? 60}
            </p>
          ) : null}
          <Link href="/transfer" className="touch mt-3 inline-flex items-center text-[14px] underline">
            {t.portfolio.transferLink}
          </Link>
        </Card>
      ) : null}

      <section className="mt-10">
        <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.milestonesTitle}</h2>
        <ol className="mt-4 space-y-3">
          {dashboard.milestones.map((milestone, index) => (
            <li
              key={milestone.key}
              className={cardClass({
                highlighted: milestone.unlocked,
                className: milestone.unlocked ? "celebrate" : "",
              })}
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

      <SignInPrompt
        message={t.portfolio.signInPrompt}
        action={t.portfolio.signInAction}
        className="mt-8"
      />

      <CourseRoadmapSection />

      <Dialog
        open={creating}
        title={t.portfolio.createTitle}
        onClose={() => setCreating(false)}
        error={createError}
      >
        <p className="text-[14px] leading-6 text-mute">{t.portfolio.createSubtitle}</p>
        <Field label={t.portfolio.name} className="mt-4">
          {(control) => (
            <input
              {...control}
              value={name}
              maxLength={PORTFOLIO_NAME_MAX_LENGTH}
              onChange={(event) => setName(event.target.value)}
             
            />
          )}
        </Field>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <Field label={t.portfolio.pathway}>
            {(control) => (
              <select
                {...control}
                value={pathway}
                onChange={(event) => {
                  setPathway(event.target.value as ApplicationPlanPathway);
                  setSelected([]);
                }}
               
              >
                <option value="ca_cc_transfer">{t.portfolio.caCcTransfer}</option>
                <option value="direct_undergrad">{t.portfolio.directUndergrad}</option>
              </select>
            )}
          </Field>
          <Field label={t.portfolio.term}>
            {(control) => (
              <select {...control} value={chosenTerm} onChange={(event) => setEntryTerm(event.target.value)}>
                {dashboard.options.entry_terms.map((term) => (
                  <option key={term} value={term}>
                    {term}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>
        <Field label={t.portfolio.major} className="mt-3">
          {(control) => (
            <select {...control} value={majorSlug} onChange={(event) => setMajorSlug(event.target.value)}>
              {dashboard.options.majors.map((major) => (
                <option key={major.slug} value={major.slug}>
                  {localize(major.name, locale)}
                </option>
              ))}
            </select>
          )}
        </Field>
        {pathway === "ca_cc_transfer" ? (
          <Field label={t.portfolio.college} className="mt-3">
            {(control) => (
              <select {...control} value={ccId} onChange={(event) => setCcId(event.target.value)}>
                {dashboard.options.community_colleges.map((college) => (
                  <option key={college.id} value={college.id}>
                    {localize(college.name, locale)}
                  </option>
                ))}
              </select>
            )}
          </Field>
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
        <Button
          size="lg"
          disabled={pending}
          onClick={() => void createPortfolio()}
          className="mt-4 w-full"
        >
          {t.portfolio.generate}
        </Button>
      </Dialog>
    </div>
  );
}
