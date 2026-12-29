"use client";

import type {
  TransferCourseStatus,
  TransferTrackerOptionsDto,
  TransferTrackerPlanDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { nextCourseStatus, percent, tagTone } from "./status";

type StatusMap = Record<string, { status: TransferCourseStatus; grade?: string | null }>;

function toStatusMap(
  source: TransferTrackerPlanDto["course_statuses"],
): StatusMap {
  const next: StatusMap = {};
  for (const [key, value] of Object.entries(source)) {
    next[key] = { status: value.status, ...(value.grade ? { grade: value.grade } : {}) };
  }
  return next;
}

export function TransferTrackerView() {
  const { t, locale } = useLanguage();
  const { user, openAuth } = useAuth();
  const [options, setOptions] = useState<TransferTrackerOptionsDto | null>(null);
  const [plan, setPlan] = useState<TransferTrackerPlanDto | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [gpaText, setGpaText] = useState("0");
  const [unitsText, setUnitsText] = useState("0");
  const saveTimer = useRef<number | null>(null);
  const planRef = useRef<TransferTrackerPlanDto | null>(null);

  useEffect(() => {
    planRef.current = plan;
  }, [plan]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const loadedOptions = await api().getTransferTrackerOptions();
        const profileId = loadProfileId() ?? undefined;
        const loadedPlan = await api().getTransferTrackerPlan({
          ...(profileId ? { profileId } : {}),
        });
        if (cancelled) {
          return;
        }
        setOptions(loadedOptions);
        setPlan(loadedPlan);
        setGpaText(String(loadedPlan.current_gpa));
        setUnitsText(String(loadedPlan.completed_transferable_units));
        if (loadedPlan.profile_id) {
          saveProfileId(loadedPlan.profile_id);
        }
        setError(null);
      } catch {
        if (!cancelled) {
          setError(t.transfer.error);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [t.transfer.error, user]);

  const persist = (next: TransferTrackerPlanDto, immediate = false) => {
    if (saveTimer.current !== null) {
      window.clearTimeout(saveTimer.current);
    }
    const send = () => {
      const profileId = next.profile_id ?? loadProfileId() ?? undefined;
      void api()
        .saveTransferTrackerProgress({
          ...(profileId ? { profile_id: profileId } : {}),
          cc_id: next.cc_id,
          major_slug: next.major_slug,
          target_school_ids: next.target_school_ids,
          current_gpa: next.current_gpa,
          completed_transferable_units: next.completed_transferable_units,
          english_completed_count: next.english_completed_count,
          math_completed: next.math_completed,
          course_statuses: toStatusMap(next.course_statuses),
          cal_getc_statuses: toStatusMap(next.cal_getc_statuses),
        })
        .then((saved) => {
          setPlan(saved);
          if (saved.profile_id) {
            saveProfileId(saved.profile_id);
          }
          setSaveError(null);
        })
        .catch(() => {
          setSaveError(t.transfer.saveError);
        });
    };
    if (immediate) {
      send();
      return;
    }
    saveTimer.current = window.setTimeout(send, 220);
  };

  const reloadPlan = async (patch: {
    ccId?: string;
    major?: string;
    targetSchools?: readonly string[];
  }) => {
    const current = planRef.current;
    const profileId = current?.profile_id ?? loadProfileId() ?? undefined;
    try {
      const loaded = await api().getTransferTrackerPlan({
        ...(profileId ? { profileId } : {}),
        ...(patch.ccId ? { ccId: patch.ccId } : current ? { ccId: current.cc_id } : {}),
        ...(patch.major ? { major: patch.major } : current ? { major: current.major_slug } : {}),
        ...(patch.targetSchools
          ? { targetSchools: patch.targetSchools }
          : current
            ? { targetSchools: current.target_school_ids }
            : {}),
      });
      const merged: TransferTrackerPlanDto = {
        ...loaded,
        current_gpa: current?.current_gpa ?? loaded.current_gpa,
        completed_transferable_units:
          current?.completed_transferable_units ?? loaded.completed_transferable_units,
        course_statuses: current?.course_statuses ?? loaded.course_statuses,
        cal_getc_statuses: current?.cal_getc_statuses ?? loaded.cal_getc_statuses,
      };
      setPlan(merged);
      setGpaText(String(merged.current_gpa));
      setUnitsText(String(merged.completed_transferable_units));
      persist(merged);
    } catch {
      setError(t.transfer.error);
    }
  };

  const updatePlan = (
    updater: (current: TransferTrackerPlanDto) => TransferTrackerPlanDto,
    immediate = false,
  ) => {
    setPlan((current) => {
      if (!current) {
        return current;
      }
      const next = updater(current);
      persist(next, immediate);
      return next;
    });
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

  if (error && !plan) {
    return (
      <div className="page fade-up">
        <h1 className="page-title">{t.transfer.title}</h1>
        <p className="mt-4 text-[15px] text-mute" role="alert">
          {error}
        </p>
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

      {!user ? (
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
              void reloadPlan({ ccId: event.target.value });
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
              void reloadPlan({ major: event.target.value });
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
                onClick={() => {
                  const next = active
                    ? plan.target_school_ids.filter((id) => id !== campus.id)
                    : [...plan.target_school_ids, campus.id];
                  if (next.length === 0) {
                    return;
                  }
                  void reloadPlan({ targetSchools: next });
                }}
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

      {saveError ? (
        <p className="mt-4 text-[14px] text-ink" role="alert">
          {saveError}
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
              onClick={() => {
                updatePlan((current) => {
                  const status = nextCourseStatus(item.status);
                  const course_statuses = {
                    ...current.course_statuses,
                    [item.id]: { status },
                  };
                  const required = current.major_prep.filter((row) => row.priority === "required");
                  const completed = required.filter((row) =>
                    row.id === item.id ? status === "completed" : row.status === "completed",
                  ).length;
                  return {
                    ...current,
                    course_statuses,
                    major_prep: current.major_prep.map((row) =>
                      row.id === item.id ? { ...row, status } : row,
                    ),
                    metrics: {
                      ...current.metrics,
                      major_prep_completed: completed,
                    },
                  };
                }, true);
              }}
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
                {item.citation.agreementStatus === "unverified" ? ` · ${t.citation.unverified}` : null}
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
              onClick={() => {
                updatePlan((current) => {
                  const status = nextCourseStatus(area.status);
                  const cal_getc_statuses = {
                    ...current.cal_getc_statuses,
                    [area.id]: { status },
                  };
                  const completed = current.cal_getc.filter((row) =>
                    row.counts_toward_eleven &&
                    (row.id === area.id ? status === "completed" : row.status === "completed"),
                  ).length;
                  return {
                    ...current,
                    cal_getc_statuses,
                    cal_getc: current.cal_getc.map((row) =>
                      row.id === area.id ? { ...row, status } : row,
                    ),
                    metrics: {
                      ...current.metrics,
                      cal_getc_completed: completed,
                      cal_getc_lab_completed:
                        area.id === "5C" ? status === "completed" : current.metrics.cal_getc_lab_completed,
                    },
                    english_completed_count:
                      Number(
                        (area.id === "1A"
                          ? status === "completed"
                          : current.cal_getc.find((row) => row.id === "1A")?.status === "completed"),
                      ) +
                      Number(
                        (area.id === "1B"
                          ? status === "completed"
                          : current.cal_getc.find((row) => row.id === "1B")?.status === "completed"),
                      ),
                    math_completed:
                      area.id === "2"
                        ? status === "completed"
                        : current.cal_getc.find((row) => row.id === "2")?.status === "completed",
                  };
                }, true);
              }}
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
