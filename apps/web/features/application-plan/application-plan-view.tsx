"use client";

import type {
  ApplicationPlanDto,
  ApplicationPlanPathway,
  ApplicationPlanTaskDto,
  ApplicationPlanTaskStatus,
} from "@opencollege/api-client";
import { localize, type Locale } from "@opencollege/shared";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { fillTemplate, formatPlanDate, nextTaskStatus } from "./status";

type ViewKey = "next" | "school" | "timeline";

function statusLabel(
  status: ApplicationPlanTaskStatus,
  labels: { todo: string; inProgress: string; done: string },
): string {
  if (status === "in_progress") {
    return labels.inProgress;
  }
  if (status === "done") {
    return labels.done;
  }
  return labels.todo;
}

function statusClass(status: ApplicationPlanTaskStatus): string {
  if (status === "done") {
    return "bg-ink text-white";
  }
  if (status === "in_progress") {
    return "border-ink bg-white text-ink";
  }
  return "border-line bg-white text-mute";
}

export function ApplicationPlanView() {
  const { t, locale } = useLanguage();
  const { user, openAuth } = useAuth();
  const router = useRouter();
  const [plan, setPlan] = useState<ApplicationPlanDto | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [view, setView] = useState<ViewKey>("next");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [draftTitle, setDraftTitle] = useState("");
  const [pending, setPending] = useState(false);

  const [pathway, setPathway] = useState<ApplicationPlanPathway>("direct_undergrad");
  const [entryTerm, setEntryTerm] = useState("Fall 2028");
  const [majorSlug, setMajorSlug] = useState("computer-science");
  const [ccId, setCcId] = useState("de-anza");
  const [targets, setTargets] = useState<string[]>(["uc-berkeley", "ucla"]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const profileId = loadProfileId() ?? undefined;
        const loaded = await api().getApplicationPlan(profileId);
        if (cancelled) {
          return;
        }
        setPlan(loaded);
        if (loaded.profile_id) {
          saveProfileId(loaded.profile_id);
        }
        if (loaded.has_plan) {
          setPathway(loaded.pathway ?? "direct_undergrad");
          setEntryTerm(loaded.entry_term ?? "Fall 2028");
          setMajorSlug(loaded.major_slug ?? "computer-science");
          setCcId(loaded.cc_id ?? "de-anza");
          setTargets(loaded.target_school_ids.length > 0 ? [...loaded.target_school_ids] : ["uc-berkeley"]);
        }
        setError(null);
      } catch {
        if (!cancelled) {
          setError(t.plan.error);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [t.plan.error, user]);

  const schoolChoices = useMemo(() => {
    if (!plan) {
      return [];
    }
    return plan.options.schools.filter((school) => school.pathways.includes(pathway));
  }, [plan, pathway]);

  const persistPlan = (next: ApplicationPlanDto) => {
    setPlan(next);
    if (next.profile_id) {
      saveProfileId(next.profile_id);
    }
  };

  const setup = async () => {
    if (targets.length < 1 || targets.length > 5) {
      setSaveError(t.plan.schoolsHint);
      return;
    }
    setPending(true);
    setSaveError(null);
    try {
      const profileId = loadProfileId() ?? undefined;
      const created = await api().setupApplicationPlan({
        ...(profileId ? { profile_id: profileId } : {}),
        pathway,
        entry_term: entryTerm,
        major_slug: majorSlug,
        target_school_ids: targets,
        ...(pathway === "ca_cc_transfer" ? { cc_id: ccId } : {}),
      });
      persistPlan(created);
      setEditing(false);
      setView("next");
    } catch {
      setSaveError(t.plan.saveError);
    } finally {
      setPending(false);
    }
  };

  const cycleTask = async (task: ApplicationPlanTaskDto) => {
    if (!plan) {
      return;
    }
    const nextStatus = nextTaskStatus(task.status);
    const remap = (item: ApplicationPlanTaskDto): ApplicationPlanTaskDto =>
      item.id === task.id ? { ...item, status: nextStatus } : item;
    const optimistic: ApplicationPlanDto = {
      ...plan,
      tasks: plan.tasks.map(remap),
      summary: plan.summary
        ? {
            ...plan.summary,
            next_up: plan.summary.next_up.map(remap),
            timeline_groups: plan.summary.timeline_groups.map((group) => ({
              ...group,
              tasks: group.tasks.map(remap),
            })),
            schools: plan.summary.schools.map((school) => ({
              ...school,
              tasks: school.tasks.map(remap),
            })),
          }
        : null,
    };
    setPlan(optimistic);
    try {
      const profileId = plan.profile_id ?? loadProfileId() ?? undefined;
      const saved = await api().updateApplicationPlanTask(task.id, {
        ...(profileId ? { profile_id: profileId } : {}),
        status: nextStatus,
      });
      persistPlan(saved);
      setSaveError(null);
    } catch {
      setPlan(plan);
      setSaveError(t.plan.saveError);
    }
  };

  const addTask = async () => {
    const title = draftTitle.trim();
    if (!title || !plan) {
      return;
    }
    setPending(true);
    try {
      const profileId = plan.profile_id ?? loadProfileId() ?? undefined;
      const saved = await api().createApplicationPlanTask({
        ...(profileId ? { profile_id: profileId } : {}),
        title,
      });
      persistPlan(saved);
      setDraftTitle("");
      setSaveError(null);
    } catch {
      setSaveError(t.plan.saveError);
    } finally {
      setPending(false);
    }
  };

  const removeTask = async (taskId: string) => {
    if (!plan) {
      return;
    }
    try {
      const profileId = plan.profile_id ?? loadProfileId() ?? undefined;
      const saved = await api().deleteApplicationPlanTask(taskId, profileId);
      persistPlan(saved);
      setSaveError(null);
    } catch {
      setSaveError(t.plan.saveError);
    }
  };

  const ask = (question: string) => {
    router.push(`/counselor?q=${encodeURIComponent(question)}`);
  };

  const pathwayLabel = (value: ApplicationPlanPathway | null): string => {
    if (value === "ca_cc_transfer") {
      return t.plan.caCcTransfer;
    }
    return t.plan.directUndergrad;
  };

  const termLabel = (value: string | null): string => {
    if (value === "Fall 2027") {
      return t.plan.fall2027;
    }
    if (value === "Fall 2028") {
      return t.plan.fall2028;
    }
    return value ?? "";
  };

  const majorLabel = (slug: string | null): string => {
    if (!plan || !slug) {
      return slug ?? "";
    }
    const match = plan.options.majors.find((item) => item.slug === slug);
    return match ? localize(match.name, locale) : slug;
  };

  const schoolName = (schoolId: string | null): string => {
    if (!schoolId || !plan) {
      return t.plan.customSchool;
    }
    const match = plan.options.schools.find((item) => item.id === schoolId);
    return match ? localize(match.name, locale) : schoolId;
  };

  if (error) {
    return (
      <div className="page fade-up">
        <p role="alert" className="text-[15px] text-mute">
          {error}
        </p>
      </div>
    );
  }

  if (!plan) {
    return (
      <div className="page fade-up">
        <p className="text-[15px] text-mute">{t.plan.loading}</p>
      </div>
    );
  }

  const showSetup = !plan.has_plan || editing;

  return (
    <div className="page fade-up overflow-x-clip">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="page-title">{t.plan.title}</h1>
          <p className="mt-3 max-w-2xl text-[15px] leading-7 text-mute">{t.plan.subtitle}</p>
        </div>
        {plan.has_plan && !editing ? (
          <button
            type="button"
            onClick={() => setEditing(true)}
            className="touch inline-flex items-center rounded-full border border-line px-4 text-[14px]"
          >
            {t.plan.editSetup}
          </button>
        ) : null}
      </div>

      {!user && plan.has_plan ? (
        <div className="mt-6 rounded-3xl border border-line bg-white px-4 py-4 sm:px-5">
          <p className="text-[15px] leading-6">{t.plan.signInPrompt}</p>
          <button
            type="button"
            onClick={() => openAuth("signin")}
            className="touch mt-3 inline-flex items-center rounded-full bg-ink px-4 text-[14px] text-white"
          >
            {t.plan.signInAction}
          </button>
        </div>
      ) : null}

      {saveError ? (
        <p role="alert" className="mt-4 text-[14px] text-mute">
          {saveError}
        </p>
      ) : null}

      {showSetup ? (
        <section className="mt-8 rounded-[28px] border border-line bg-white p-4 sm:p-6">
          <h2 className="text-[22px] font-semibold tracking-tight">{t.plan.setupTitle}</h2>
          <p className="mt-2 text-[15px] leading-6 text-mute">{t.plan.setupSubtitle}</p>

          <fieldset className="mt-6">
            <legend className="text-[13px] text-mute">{t.plan.pathway}</legend>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {(
                [
                  ["direct_undergrad", t.plan.directUndergrad],
                  ["ca_cc_transfer", t.plan.caCcTransfer],
                ] as const
              ).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  onClick={() => {
                    setPathway(value);
                    setTargets((current) =>
                      current.filter((id) =>
                        plan.options.schools.some(
                          (school) => school.id === id && school.pathways.includes(value),
                        ),
                      ),
                    );
                  }}
                  className={`touch rounded-2xl border px-4 text-left text-[15px] ${
                    pathway === value ? "border-ink bg-ink text-white" : "border-line bg-paper"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>

          {pathway === "ca_cc_transfer" ? (
            <label className="mt-5 block">
              <span className="text-[13px] text-mute">{t.plan.college}</span>
              <select
                className="field mt-2"
                value={ccId}
                onChange={(event) => setCcId(event.target.value)}
              >
                {plan.options.community_colleges.map((college) => (
                  <option key={college.id} value={college.id}>
                    {localize(college.name, locale)}
                  </option>
                ))}
              </select>
            </label>
          ) : null}

          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <label className="block">
              <span className="text-[13px] text-mute">{t.plan.term}</span>
              <select
                className="field mt-2"
                value={entryTerm}
                onChange={(event) => setEntryTerm(event.target.value)}
              >
                {plan.options.entry_terms.map((term) => (
                  <option key={term} value={term}>
                    {term === "Fall 2027" ? t.plan.fall2027 : term === "Fall 2028" ? t.plan.fall2028 : term}
                  </option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="text-[13px] text-mute">{t.plan.major}</span>
              <select
                className="field mt-2"
                value={majorSlug}
                onChange={(event) => setMajorSlug(event.target.value)}
              >
                {plan.options.majors.map((major) => (
                  <option key={major.slug} value={major.slug}>
                    {localize(major.name, locale)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <fieldset className="mt-5">
            <legend className="text-[13px] text-mute">{t.plan.schools}</legend>
            <p className="mt-1 text-[13px] text-mute">{t.plan.schoolsHint}</p>
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {schoolChoices.map((school) => {
                const selected = targets.includes(school.id);
                return (
                  <button
                    key={school.id}
                    type="button"
                    onClick={() => {
                      setTargets((current) => {
                        if (current.includes(school.id)) {
                          return current.filter((id) => id !== school.id);
                        }
                        if (current.length >= 5) {
                          return current;
                        }
                        return [...current, school.id];
                      });
                    }}
                    className={`touch rounded-2xl border px-4 text-left text-[15px] ${
                      selected ? "border-ink bg-ink text-white" : "border-line bg-paper"
                    }`}
                  >
                    {localize(school.name, locale)}
                  </button>
                );
              })}
            </div>
          </fieldset>

          <div className="mt-6 flex flex-wrap gap-2">
            <button
              type="button"
              disabled={pending || targets.length < 1}
              onClick={() => void setup()}
              className="touch inline-flex items-center rounded-full bg-ink px-5 text-[15px] text-white disabled:opacity-50"
            >
              {t.plan.generate}
            </button>
            {plan.has_plan ? (
              <button
                type="button"
                onClick={() => setEditing(false)}
                className="touch inline-flex items-center rounded-full border border-line px-5 text-[15px]"
              >
                {t.plan.cancelSetup}
              </button>
            ) : null}
          </div>
        </section>
      ) : (
        <>
          {plan.summary ? (
            <section className="mt-8 rounded-[28px] border border-line bg-white p-4 sm:p-6">
              <div className="flex items-end justify-between gap-3">
                <div>
                  <p className="text-[13px] text-mute">{t.plan.readiness}</p>
                  <p className="mt-1 text-[28px] font-semibold tracking-tight">
                    {plan.summary.overall_readiness_pct}%
                  </p>
                </div>
                <p className="text-[13px] text-mute">
                  {fillTemplate(t.plan.readyOf, {
                    done: String(plan.summary.completed_count),
                    total: String(plan.summary.total_count),
                  })}
                </p>
              </div>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-paper">
                <div
                  className="h-full rounded-full bg-ink"
                  style={{ width: `${Math.min(plan.summary.overall_readiness_pct, 100)}%` }}
                />
              </div>
              <p className="mt-3 text-[13px] text-mute">
                {pathwayLabel(plan.pathway)} · {termLabel(plan.entry_term)} · {majorLabel(plan.major_slug)}
              </p>
            </section>
          ) : null}

          <div className="mt-6 grid grid-cols-3 gap-1 rounded-full border border-line bg-white p-1">
            {(
              [
                ["next", t.plan.nextUp],
                ["school", t.plan.bySchool],
                ["timeline", t.plan.timeline],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setView(key)}
                className={`touch rounded-full px-2 text-[13px] sm:text-[14px] ${
                  view === key ? "bg-ink text-white" : "text-mute"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {view === "next" && plan.summary ? (
            <section className="mt-6 space-y-3">
              {plan.summary.next_up.length === 0 ? (
                <p className="text-[15px] text-mute">{t.plan.emptyNext}</p>
              ) : (
                plan.summary.next_up.map((task) => (
                  <TaskRow
                    key={task.id}
                    task={task}
                    locale={locale}
                    schoolName={schoolName(task.school_id)}
                    labels={t.plan}
                    verifiedLabel={t.citation.verified}
                    onCycle={() => void cycleTask(task)}
                    onAsk={() =>
                      ask(
                        fillTemplate(t.plan.askTask, {
                          task: localize(task.title, locale),
                          school: schoolName(task.school_id),
                          major: majorLabel(plan.major_slug),
                          pathway: pathwayLabel(plan.pathway),
                          term: termLabel(plan.entry_term),
                        }),
                      )
                    }
                    {...(task.is_custom ? { onDelete: () => void removeTask(task.id) } : {})}
                  />
                ))
              )}
              <form
                className="flex items-center gap-2 pt-2"
                onSubmit={(event) => {
                  event.preventDefault();
                  void addTask();
                }}
              >
                <input
                  value={draftTitle}
                  onChange={(event) => setDraftTitle(event.target.value)}
                  placeholder={t.plan.addTask}
                  className="field min-w-0"
                />
                <button
                  type="submit"
                  disabled={pending || draftTitle.trim().length === 0}
                  className="touch shrink-0 rounded-full bg-ink px-4 text-[15px] text-white disabled:opacity-50"
                >
                  {t.plan.add}
                </button>
              </form>
            </section>
          ) : null}

          {view === "school" && plan.summary ? (
            <section className="mt-6 space-y-4">
              {plan.pathway === "ca_cc_transfer" && plan.summary.transfer_tracker ? (
                <Link
                  href={plan.summary.transfer_tracker.href}
                  className="flex min-h-[44px] flex-col justify-center rounded-[28px] border border-line bg-white px-4 py-4 sm:px-5"
                >
                  <p className="text-[13px] text-mute">{t.plan.transferSummary}</p>
                  <p className="mt-1 text-[16px] font-medium">{t.plan.transferLink}</p>
                  {plan.summary.transfer_tracker.present ? (
                    <p className="mt-2 text-[13px] leading-6 text-mute">
                      {fillTemplate(t.plan.units, {
                        done: String(plan.summary.transfer_tracker.transferable_units_completed ?? 0),
                        total: String(plan.summary.transfer_tracker.transferable_units_target ?? 60),
                      })}
                      {" · "}
                      {fillTemplate(t.plan.majorPrep, {
                        done: String(plan.summary.transfer_tracker.major_prep_completed ?? 0),
                        total: String(plan.summary.transfer_tracker.major_prep_total ?? 0),
                      })}
                      {" · "}
                      {fillTemplate(t.plan.calGetc, {
                        done: String(plan.summary.transfer_tracker.cal_getc_completed ?? 0),
                        total: String(plan.summary.transfer_tracker.cal_getc_total ?? 11),
                      })}
                    </p>
                  ) : null}
                </Link>
              ) : null}
              {plan.summary.schools.map((school) => {
                const open = expanded[school.id] ?? false;
                return (
                  <article key={school.id} className="rounded-[28px] border border-line bg-white p-4 sm:p-5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h2 className="break-words text-[20px] font-semibold tracking-tight">
                          {localize(school.name, locale)}
                        </h2>
                        <p className="mt-1 text-[13px] text-mute">
                          {localize(school.pathway_badge, locale)}
                          {school.application_deadline
                            ? ` · ${t.plan.deadline} ${formatPlanDate(school.application_deadline, locale, t.plan.noDue)}`
                            : ""}
                        </p>
                      </div>
                      <p className="text-[20px] font-semibold">{school.readiness_pct}%</p>
                    </div>
                    <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-paper">
                      <div
                        className="h-full rounded-full bg-ink"
                        style={{ width: `${Math.min(school.readiness_pct, 100)}%` }}
                      />
                    </div>
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setExpanded((current) => ({ ...current, [school.id]: !open }))
                        }
                        className="touch inline-flex items-center rounded-full border border-line px-4 text-[14px]"
                      >
                        {open ? t.plan.collapse : t.plan.expand}
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          ask(
                            fillTemplate(t.plan.askSchool, {
                              school: localize(school.name, locale),
                              major: majorLabel(plan.major_slug),
                              pathway: pathwayLabel(plan.pathway),
                              term: termLabel(plan.entry_term),
                            }),
                          )
                        }
                        className="touch inline-flex items-center rounded-full border border-line px-4 text-[14px]"
                      >
                        {t.plan.askAi}
                      </button>
                    </div>
                    {open ? (
                      <div className="mt-4 space-y-3">
                        {school.tasks.map((task) => (
                          <TaskRow
                            key={task.id}
                            task={task}
                            locale={locale}
                            schoolName={localize(school.name, locale)}
                            labels={t.plan}
                            verifiedLabel={t.citation.verified}
                            onCycle={() => void cycleTask(task)}
                            onAsk={() =>
                              ask(
                                fillTemplate(t.plan.askTask, {
                                  task: localize(task.title, locale),
                                  school: localize(school.name, locale),
                                  major: majorLabel(plan.major_slug),
                                  pathway: pathwayLabel(plan.pathway),
                                  term: termLabel(plan.entry_term),
                                }),
                              )
                            }
                            {...(task.is_custom ? { onDelete: () => void removeTask(task.id) } : {})}
                          />
                        ))}
                        <CitationChip citation={school.citation} verifiedLabel={t.citation.verified} />
                      </div>
                    ) : null}
                  </article>
                );
              })}
            </section>
          ) : null}

          {view === "timeline" && plan.summary ? (
            <section className="mt-6 space-y-6">
              {plan.summary.timeline_groups.map((group) => (
                <div key={group.key}>
                  <div className="flex items-end justify-between gap-3">
                    <h2 className="text-[18px] font-semibold tracking-tight">
                      {localize(group.label, locale)}
                    </h2>
                    <p className="text-[13px] text-mute">
                      {group.completed_count}/{group.total_count}
                    </p>
                  </div>
                  <div className="mt-3 space-y-3">
                    {group.tasks.map((task) => (
                      <TaskRow
                        key={task.id}
                        task={task}
                        locale={locale}
                        schoolName={schoolName(task.school_id)}
                        labels={t.plan}
                        verifiedLabel={t.citation.verified}
                        onCycle={() => void cycleTask(task)}
                        onAsk={() =>
                          ask(
                            fillTemplate(t.plan.askTask, {
                              task: localize(task.title, locale),
                              school: schoolName(task.school_id),
                              major: majorLabel(plan.major_slug),
                              pathway: pathwayLabel(plan.pathway),
                              term: termLabel(plan.entry_term),
                            }),
                          )
                        }
                        {...(task.is_custom ? { onDelete: () => void removeTask(task.id) } : {})}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </section>
          ) : null}
        </>
      )}
    </div>
  );
}

function TaskRow({
  task,
  locale,
  schoolName,
  labels,
  verifiedLabel,
  onCycle,
  onAsk,
  onDelete,
}: {
  readonly task: ApplicationPlanTaskDto;
  readonly locale: Locale;
  readonly schoolName: string;
  readonly labels: {
    readonly todo: string;
    readonly inProgress: string;
    readonly done: string;
    readonly askAi: string;
    readonly deleteTask: string;
    readonly due: string;
    readonly noDue: string;
  };
  readonly verifiedLabel: string;
  readonly onCycle: () => void;
  readonly onAsk: () => void;
  readonly onDelete?: () => void;
}) {
  return (
    <article className="rounded-[24px] border border-line bg-white p-4">
      <div className="flex items-start gap-3">
        <button
          type="button"
          onClick={onCycle}
          className={`touch shrink-0 rounded-full border px-3 text-[12px] ${statusClass(task.status)}`}
        >
          {statusLabel(task.status, labels)}
        </button>
        <div className="min-w-0 flex-1">
          <p className="break-words text-[15px] font-medium leading-6">{localize(task.title, locale)}</p>
          <p className="mt-1 break-words text-[13px] leading-6 text-mute">
            {schoolName} · {labels.due} {formatPlanDate(task.due_date, locale, labels.noDue)}
          </p>
          {task.description.en ? (
            <p className="mt-2 break-words text-[13px] leading-6 text-mute">
              {localize(task.description, locale)}
            </p>
          ) : null}
          {task.citation ? (
            <div className="mt-3">
              <CitationChip citation={task.citation} verifiedLabel={verifiedLabel} />
            </div>
          ) : null}
        </div>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={onAsk}
          className="touch inline-flex items-center rounded-full border border-line px-3 text-[13px] text-mute"
        >
          {labels.askAi}
        </button>
        {onDelete ? (
          <button
            type="button"
            onClick={onDelete}
            className="touch inline-flex items-center rounded-full border border-line px-3 text-[13px] text-mute"
          >
            {labels.deleteTask}
          </button>
        ) : null}
      </div>
    </article>
  );
}
