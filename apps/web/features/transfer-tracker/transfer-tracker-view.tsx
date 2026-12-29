"use client";

import type {
  TransferCourseStatus,
  TransferTrackerOptionsDto,
  TransferTrackerPlanDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { LoadError } from "@/components/load-error";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { cycleCalGetcArea, cycleCourse, toSaveRequest } from "./plan-updates";
import { createSaveQueue } from "./save-queue";
import { percent, tagTone } from "./status";

type Selection = {
  readonly ccId: string;
  readonly major: string;
  readonly targetSchools: readonly string[];
};

const SAVE_DELAY_MS = 220;

export function TransferTrackerView() {
  const { t, locale } = useLanguage();
  const { user, ready, signedOut, openAuth } = useAuth();
  const [options, setOptions] = useState<TransferTrackerOptionsDto | null>(null);
  const [plan, setPlan] = useState<TransferTrackerPlanDto | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [selectionFailed, setSelectionFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [gpaText, setGpaText] = useState("0");
  const [unitsText, setUnitsText] = useState("0");
  const planRef = useRef<TransferTrackerPlanDto | null>(null);
  const selectionRef = useRef<Selection | null>(null);
  const userId = user?.id;

  // The ref always holds the latest plan, so quick edits build on each other between renders.
  const showPlan = useCallback((next: TransferTrackerPlanDto) => {
    planRef.current = next;
    setPlan(next);
  }, []);

  const [saves] = useState(() =>
    createSaveQueue<TransferTrackerPlanDto, TransferTrackerPlanDto>({
      delayMs: SAVE_DELAY_MS,
      send: async (next) => {
        const saved = await api().saveTransferTrackerProgress(
          toSaveRequest(next, next.profile_id ?? loadProfileId()),
        );
        if (saved.profile_id) {
          saveProfileId(saved.profile_id);
        }
        return saved;
      },
      onSaved: (saved) => {
        showPlan(saved);
        setSaveFailed(false);
      },
      onError: () => setSaveFailed(true),
    }),
  );

  useEffect(() => {
    if (!ready) {
      return;
    }
    let cancelled = false;
    const load = async () => {
      try {
        const profileId = loadProfileId();
        const [loadedOptions, loadedPlan] = await Promise.all([
          api().getTransferTrackerOptions(),
          api().getTransferTrackerPlan(profileId ? { profileId } : {}),
        ]);
        if (cancelled) {
          return;
        }
        setOptions(loadedOptions);
        setLoadFailed(false);
        if (saves.isBusy()) {
          return;
        }
        showPlan(loadedPlan);
        setGpaText(String(loadedPlan.current_gpa));
        setUnitsText(String(loadedPlan.completed_transferable_units));
        if (loadedPlan.profile_id) {
          saveProfileId(loadedPlan.profile_id);
        }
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
  }, [ready, userId, loadAttempt, saves, showPlan]);

  const updatePlan = (
    updater: (current: TransferTrackerPlanDto) => TransferTrackerPlanDto,
    immediate = false,
  ) => {
    if (!planRef.current) {
      return;
    }
    const next = updater(planRef.current);
    showPlan(next);
    saves.schedule(next, { immediate });
  };

  const currentSelection = (): Selection | null => {
    const current = planRef.current;
    return (
      selectionRef.current ??
      (current && {
        ccId: current.cc_id,
        major: current.major_slug,
        targetSchools: current.target_school_ids,
      })
    );
  };

  const changeSelection = async (patch: Partial<Selection>) => {
    const base = currentSelection();
    if (!base) {
      return;
    }
    const wanted = { ...base, ...patch };
    selectionRef.current = wanted;
    try {
      const profileId = planRef.current?.profile_id ?? loadProfileId();
      const loaded = await api().getTransferTrackerPlan({
        ...(profileId ? { profileId } : {}),
        ...wanted,
      });
      if (selectionRef.current !== wanted) {
        return;
      }
      selectionRef.current = null;
      setSelectionFailed(false);
      updatePlan((current) => ({
        ...loaded,
        current_gpa: current.current_gpa,
        completed_transferable_units: current.completed_transferable_units,
        course_statuses: current.course_statuses,
        cal_getc_statuses: current.cal_getc_statuses,
      }));
    } catch {
      if (selectionRef.current === wanted) {
        selectionRef.current = null;
        setSelectionFailed(true);
      }
    }
  };

  const toggleTarget = (campusId: string) => {
    const targets = currentSelection()?.targetSchools ?? [];
    const next = targets.includes(campusId)
      ? targets.filter((id) => id !== campusId)
      : [...targets, campusId];
    if (next.length > 0) {
      void changeSelection({ targetSchools: next });
    }
  };

  const college = options?.community_colleges.find((item) => item.id === plan?.cc_id);
  const unitPercent = plan
    ? percent(plan.completed_transferable_units, plan.metrics.transferable_units_target_native)
    : 0;
  const majorPercent = plan
    ? percent(plan.metrics.major_prep_completed, plan.metrics.major_prep_total)
    : 0;
  const calGetcPercent = plan
    ? percent(plan.metrics.cal_getc_completed, plan.metrics.cal_getc_total)
    : 0;

  const statusLabel = (status: TransferCourseStatus) => {
    if (status === "completed") return t.transfer.completed;
    if (status === "in_progress") return t.transfer.inProgress;
    return t.transfer.notStarted;
  };

  const tagLabel = (status: TransferTrackerPlanDto["tag_evaluations"][number]["status"]) => {
    if (status === "eligible") return t.transfer.eligible;
    if (status === "on_track") return t.transfer.onTrack;
    if (status === "at_risk") return t.transfer.atRisk;
    if (status === "not_eligible") return t.transfer.notEligible;
    return t.transfer.notOffered;
  };

  const selectedTargets = useMemo(() => new Set(plan?.target_school_ids ?? []), [plan]);

  if (loadFailed && !plan) {
    return (
      <div className="page fade-up">
        <h1 className="page-title">{t.transfer.title}</h1>
        <LoadError
          message={t.transfer.error}
          onRetry={() => setLoadAttempt((attempt) => attempt + 1)}
        />
      </div>
    );
  }

  if (!options || !plan) {
    return (
      <div className="page fade-up">
        <h1 className="page-title">{t.transfer.title}</h1>
        <p className="mt-4 text-[15px] text-mute">{t.transfer.loading}</p>
      </div>
    );
  }

  return (
    <div className="page fade-up overflow-x-clip">
      <h1 className="page-title">{t.transfer.title}</h1>
      <p className="mt-3 max-w-2xl text-[15px] leading-7 text-mute">{t.transfer.subtitle}</p>
      <div className="mt-5 rounded-3xl border border-line bg-white px-5 py-4">
        <p className="text-[14px] leading-6">{t.portfolio.transferBanner}</p>
        <Link href="/plan" className="touch mt-3 inline-flex items-center text-[14px] underline">
          {t.portfolio.openPlan}
        </Link>
      </div>

      {signedOut ? (
        <div className="mt-6 rounded-3xl border border-line bg-white px-4 py-4 sm:px-5">
          <p className="text-[15px] leading-6">{t.transfer.signInPrompt}</p>
          <button
            type="button"
            onClick={() => openAuth("signup")}
            className="touch mt-3 inline-flex items-center rounded-full bg-ink px-4 text-[14px] text-white"
          >
            {t.transfer.signInAction}
          </button>
        </div>
      ) : null}

      <section className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <label className="block min-w-0">
          <span className="mb-2 block text-[13px] text-mute">{t.transfer.college}</span>
          <select
            className="field"
            value={plan.cc_id}
            onChange={(event) => {
              void changeSelection({ ccId: event.target.value });
            }}
          >
            {options.community_colleges.map((item) => (
              <option key={item.id} value={item.id}>
                {localize(item.name, locale)}
              </option>
            ))}
          </select>
        </label>
        <label className="block min-w-0">
          <span className="mb-2 block text-[13px] text-mute">{t.transfer.major}</span>
          <select
            className="field"
            value={plan.major_slug}
            onChange={(event) => {
              void changeSelection({ major: event.target.value });
            }}
          >
            {options.majors.map((item) => (
              <option key={item.slug} value={item.slug}>
                {localize(item.name, locale)}
              </option>
            ))}
          </select>
        </label>
        <label className="block min-w-0">
          <span className="mb-2 block text-[13px] text-mute">{t.transfer.gpa}</span>
          <input
            className="field"
            type="number"
            min={0}
            max={4}
            step={0.01}
            inputMode="decimal"
            value={gpaText}
            onChange={(event) => {
              const raw = event.target.value;
              setGpaText(raw);
              if (raw.trim() === "") {
                return;
              }
              const value = Number(raw);
              if (!Number.isFinite(value)) {
                return;
              }
              const clamped = Math.min(4, Math.max(0, value));
              if (clamped !== value) {
                setGpaText(String(clamped));
              }
              updatePlan((current) => ({
                ...current,
                current_gpa: clamped,
              }));
            }}
            onBlur={() => {
              const value = Number(gpaText);
              const clamped = Number.isFinite(value) ? Math.min(4, Math.max(0, value)) : 0;
              setGpaText(String(clamped));
              updatePlan((current) => ({ ...current, current_gpa: clamped }));
            }}
          />
        </label>
        <label className="block min-w-0 sm:col-span-2 lg:col-span-2">
          <span className="mb-2 block text-[13px] text-mute">
            {t.transfer.units} · {plan.unit_system === "quarter" ? t.transfer.unitsQuarter : t.transfer.unitsSemester}
          </span>
          <input
            className="field"
            type="number"
            min={0}
            max={200}
            step={0.5}
            inputMode="decimal"
            value={unitsText}
            onChange={(event) => {
              const raw = event.target.value;
              setUnitsText(raw);
              if (raw.trim() === "") {
                return;
              }
              const value = Number(raw);
              if (!Number.isFinite(value)) {
                return;
              }
              const clamped = Math.min(200, Math.max(0, value));
              if (clamped !== value) {
                setUnitsText(String(clamped));
              }
              updatePlan((current) => ({
                ...current,
                completed_transferable_units: clamped,
              }));
            }}
            onBlur={() => {
              const value = Number(unitsText);
              const clamped = Number.isFinite(value) ? Math.min(200, Math.max(0, value)) : 0;
              setUnitsText(String(clamped));
              updatePlan((current) => ({ ...current, completed_transferable_units: clamped }));
            }}
          />
        </label>
      </section>

      <p className="mt-3 text-[13px] leading-6 text-mute">
        {plan.unit_system === "quarter" ? t.transfer.quarterNote : t.transfer.semesterNote}
        {college ? ` · ${college.city}` : ""}
      </p>

      <fieldset className="mt-5 min-w-0">
        <legend className="mb-2 text-[13px] text-mute">{t.transfer.targets}</legend>
        <div className="flex flex-wrap gap-2">
          {options.campuses.map((campus) => {
            const active = selectedTargets.has(campus.id);
            return (
              <button
                key={campus.id}
                type="button"
                aria-pressed={active}
                onClick={() => toggleTarget(campus.id)}
                className={`touch rounded-full px-3 text-[13px] ${
                  active ? "bg-ink text-white" : "border border-line bg-white text-ink"
                }`}
              >
                {localize(campus.name, locale)}
              </button>
            );
          })}
        </div>
      </fieldset>
      {selectionFailed ? (
        <p className="mt-3 text-[14px]" role="alert">
          {t.transfer.saveError}
        </p>
      ) : null}

      <section className="mt-8 grid gap-3 sm:grid-cols-3">
        <MetricCard
          label={t.transfer.metricUnits}
          value={`${Math.round(unitPercent)}%`}
          detail={t.transfer.unitsOf
            .replace("{done}", String(plan.completed_transferable_units))
            .replace("{total}", String(plan.metrics.transferable_units_target_native))}
        />
        <MetricCard
          label={t.transfer.metricMajor}
          value={`${majorPercent}%`}
          detail={t.transfer.unitsOf
            .replace("{done}", String(plan.metrics.major_prep_completed))
            .replace("{total}", String(plan.metrics.major_prep_total))}
        />
        <MetricCard
          label={t.transfer.metricCalGetc}
          value={`${calGetcPercent}%`}
          detail={t.transfer.unitsOf
            .replace("{done}", String(plan.metrics.cal_getc_completed))
            .replace("{total}", String(plan.metrics.cal_getc_total))}
        />
      </section>

      {saveFailed ? (
        <p className="mt-4 text-[14px] text-ink" role="alert">
          {t.transfer.saveError}
        </p>
      ) : null}

      <section className="mt-10">
        <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.majorPrep}</h2>
        <p className="mt-2 text-[13px] text-mute">{t.transfer.cycleStatus}</p>
        <div className="mt-4 grid gap-3">
          {plan.major_prep.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => updatePlan((current) => cycleCourse(current, item.id), true)}
              className="touch flex w-full min-w-0 flex-col rounded-3xl border border-line bg-white px-4 py-4 text-left sm:px-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[16px] font-medium">{localize(item.title, locale)}</span>
                <span className="rounded-full bg-paper px-3 py-1 text-[12px] text-mute">
                  {statusLabel(item.status)}
                </span>
              </div>
              <p className="mt-2 break-words text-[13px] leading-6 text-mute">
                {item.courses.map((course) => `${course.code} · ${course.units}`).join("  ·  ")}
              </p>
              <p className="mt-1 text-[12px] text-mute">
                {item.priority === "required" ? t.transfer.required : t.transfer.recommended}
                {" · "}
                <a
                  href={item.citation.sourceUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="underline"
                  onClick={(event) => event.stopPropagation()}
                >
                  {item.citation.sourceName}
                </a>
              </p>
            </button>
          ))}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.calGetc}</h2>
        <div className="mt-4 grid gap-3">
          {plan.cal_getc.map((area) => (
            <button
              key={area.id}
              type="button"
              onClick={() => updatePlan((current) => cycleCalGetcArea(current, area.id), true)}
              className="touch flex w-full min-w-0 items-center justify-between gap-3 rounded-3xl border border-line bg-white px-4 py-4 text-left sm:px-5"
            >
              <span className="min-w-0">
                <span className="block text-[12px] text-mute">
                  {area.code}
                  {area.id === "5C" ? ` · ${t.transfer.lab}` : ""}
                </span>
                <span className="mt-1 block break-words text-[16px] font-medium">
                  {localize(area.title, locale)}
                </span>
                <span className="mt-1 block text-[12px] text-mute">
                  {plan.unit_system === "quarter" ? area.quarter_units : area.semester_units}{" "}
                  {plan.unit_system === "quarter" ? t.transfer.unitsQuarter : t.transfer.unitsSemester}
                </span>
              </span>
              <span className="shrink-0 rounded-full bg-paper px-3 py-1 text-[12px] text-mute">
                {statusLabel(area.status)}
              </span>
            </button>
          ))}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-[22px] font-semibold tracking-tight">{t.transfer.tag}</h2>
        <div className="mt-4 grid gap-3">
          {plan.tag_evaluations.map((evaluation) => (
            <article
              key={evaluation.campus_id}
              className="rounded-3xl border border-line bg-white px-4 py-4 sm:px-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-[16px] font-medium">{localize(evaluation.campus_name, locale)}</h3>
                <span className={`rounded-full px-3 py-1 text-[12px] ${tagTone(evaluation.status)}`}>
                  {tagLabel(evaluation.status)}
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
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

function MetricCard({
  label,
  value,
  detail,
}: {
  readonly label: string;
  readonly value: string;
  readonly detail: string;
}) {
  return (
    <article className="rounded-3xl border border-line bg-white px-4 py-5 sm:px-5">
      <p className="text-[13px] text-mute">{label}</p>
      <p className="mt-2 text-[32px] font-semibold tracking-tight">{value}</p>
      <p className="mt-1 text-[13px] text-mute">{detail}</p>
    </article>
  );
}
