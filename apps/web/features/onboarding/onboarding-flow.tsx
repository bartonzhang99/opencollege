"use client";

import type { InstitutionSummaryDto } from "@opencollege/api-client";
import { localize, type Track } from "@opencollege/shared";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useId, useState, type ReactNode } from "react";
import { LoadError } from "@/components/load-error";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { saveProfile, saveProfileId } from "@/lib/profile-store";
import {
  EMPTY_PROFILE_FORM,
  readProfileForm,
  type FieldProblem,
  type ProfileField,
  type ProfileForm,
  type ProfileProblems,
} from "./profile-form";

type Step = 1 | 2 | 3;
type TextField = Exclude<ProfileField, "targets" | "englishKind">;

const ENGLISH_KINDS = ["none", "toefl", "ielts", "duolingo"] as const;

export function OnboardingFlow() {
  const { t, locale } = useLanguage();
  const router = useRouter();
  const [step, setStep] = useState<Step>(1);
  const [track, setTrack] = useState<Track | null>(null);
  const [form, setForm] = useState<ProfileForm>(EMPTY_PROFILE_FORM);
  const [problems, setProblems] = useState<ProfileProblems>({});
  const [schools, setSchools] = useState<readonly InstitutionSummaryDto[]>([]);
  const [schoolsFailed, setSchoolsFailed] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [pending, setPending] = useState(false);

  const loadSchools = useCallback(() => {
    setSchoolsFailed(false);
    api()
      .explore()
      .then((result) => setSchools(result.institutions))
      .catch(() => setSchoolsFailed(true));
  }, []);

  useEffect(loadSchools, [loadSchools]);

  const colleges = schools.filter((school) => school.kind === "community_college");
  const targetChoices = schools.filter(
    (school) =>
      school.kind === "university" && (track !== "cc_transfer" || school.id.startsWith("uc")),
  );

  const update = (change: Partial<ProfileForm>) => {
    setForm((current) => ({ ...current, ...change }));
    setProblems((current) => {
      const remaining = { ...current };
      for (const field of Object.keys(change) as ProfileField[]) {
        delete remaining[field];
      }
      return remaining;
    });
  };

  const chooseTrack = (next: Track) => {
    if (next !== track) {
      setTrack(next);
      // The tracks offer different schools, so a hidden choice must not be saved.
      setForm((current) => ({ ...current, targets: [] }));
      setProblems({});
    }
  };

  const toggleTarget = (id: string) => {
    update({
      targets: form.targets.includes(id)
        ? form.targets.filter((item) => item !== id)
        : [...form.targets, id],
    });
  };

  const leaveProfileStep = () => {
    if (!track) {
      return;
    }
    const found = readProfileForm(track, form).problems ?? {};
    setProblems(found);
    if (Object.keys(found).length === 0) {
      setStep(3);
    }
  };

  const submit = async () => {
    const profile = track ? readProfileForm(track, form).profile : null;
    if (!profile) {
      return;
    }
    setPending(true);
    setSaveFailed(false);
    saveProfile(profile);
    try {
      const saved = await api().saveProfile(profile);
      saveProfileId(saved.id);
    } catch {
      // Keep try-first local access even if profile persistence is unavailable.
    }
    try {
      await api().roadmap(profile);
      router.push("/plan");
    } catch {
      setSaveFailed(true);
      setPending(false);
    }
  };

  const describe = (problem: FieldProblem) =>
    "limit" in problem
      ? fill(t.start[problem.kind], { limit: problem.limit })
      : t.start[problem.kind];

  const textField = (
    field: TextField,
    label: string,
    example: string,
    inputMode: "decimal" | "numeric" | "text" = "decimal",
  ) => (
    <Field label={label} error={problems[field] && describe(problems[field])}>
      {(control) => (
        <input
          {...control}
          value={form[field]}
          onChange={(event) => update({ [field]: event.target.value })}
          placeholder={fill(t.start.example, { value: example })}
          className="field"
          inputMode={inputMode}
        />
      )}
    </Field>
  );

  const selectField = (
    field: TextField | "englishKind",
    label: string,
    options: readonly { readonly value: string; readonly label: string }[],
  ) => (
    <Field label={label} error={problems[field] && describe(problems[field])}>
      {(control) => (
        <select
          {...control}
          value={form[field]}
          onChange={(event) => update({ [field]: event.target.value })}
          className="field"
        >
          <option value="" disabled>
            {t.start.choose}
          </option>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      )}
    </Field>
  );

  const majorField = selectField(
    "major",
    t.start.major,
    Object.entries(t.majors).map(([value, label]) => ({ value, label })),
  );

  return (
    <div className="mx-auto w-full max-w-2xl px-5 py-10 fade-up md:py-16">
      <p className="text-[13px] text-mute">
        {`${step} / 3 · `}
        {step === 1 ? t.start.stepTrack : step === 2 ? t.start.stepProfile : t.start.stepGoals}
      </p>
      <h1 className="page-title mt-3">{t.start.title}</h1>
      <p className="mt-3 text-[15px] leading-7 text-mute">{t.start.subtitle}</p>

      {step === 1 ? (
        <div className="mt-8 grid gap-3">
          {(["undergrad", "cc_transfer"] as const).map((choice) => (
            <button
              key={choice}
              type="button"
              aria-pressed={track === choice}
              onClick={() => chooseTrack(choice)}
              className={`min-h-[56px] rounded-3xl border px-5 py-5 text-left text-[16px] ${track === choice ? "border-ink" : "border-line"}`}
            >
              {choice === "undergrad" ? t.start.undergrad : t.start.transfer}
            </button>
          ))}
        </div>
      ) : null}

      {step === 2 && track === "undergrad" ? (
        <div className="mt-8 space-y-4">
          {selectField(
            "grade",
            t.start.grade,
            ["9", "10", "11", "12"].map((value) => ({ value, label: value })),
          )}
          {textField("gpa", t.start.gpa, "3.80")}
          {majorField}
          {selectField(
            "englishKind",
            t.start.english,
            ENGLISH_KINDS.map((kind) => ({
              value: kind,
              label: kind === "none" ? t.start.englishNone : t.start[kind],
            })),
          )}
          {form.englishKind !== "" && form.englishKind !== "none"
            ? textField("score", t.start.score, { toefl: "105", ielts: "7.5", duolingo: "125" }[form.englishKind])
            : null}
          {textField("budget", t.start.budget, "70000", "numeric")}
        </div>
      ) : null}

      {step === 2 && track === "cc_transfer" ? (
        <div className="mt-8 space-y-4">
          {selectField(
            "collegeId",
            t.start.college,
            colleges.map((college) => ({ value: college.id, label: localize(college.name, locale) })),
          )}
          {textField("gpa", t.start.gpa, "3.80")}
          {textField("majorGpa", t.start.majorGpa, "3.70")}
          {textField("units", t.start.units, "45")}
          {textField("courses", `${t.start.courses} (${t.start.optional})`, "MATH 1A, CIS 22A", "text")}
          {majorField}
        </div>
      ) : null}

      {step === 3 ? (
        <fieldset className="mt-8">
          <legend className="text-[13px] text-mute">
            {t.start.targets} ({t.start.optional})
          </legend>
          <div className="mt-3 grid gap-2">
            {targetChoices.map((school) => (
              <label
                key={school.id}
                className="flex min-h-[48px] items-center justify-between gap-3 rounded-2xl border border-line bg-white px-4 py-3 text-[16px]"
              >
                <span className="min-w-0 break-words">{localize(school.name, locale)}</span>
                <input
                  type="checkbox"
                  className="h-6 w-6 shrink-0 accent-ink"
                  checked={form.targets.includes(school.id)}
                  onChange={() => toggleTarget(school.id)}
                />
              </label>
            ))}
          </div>
        </fieldset>
      ) : null}

      {schoolsFailed && step > 1 ? (
        <LoadError message={t.start.loadError} onRetry={loadSchools} />
      ) : null}
      {Object.keys(problems).length > 0 || saveFailed ? (
        <p className="mt-6 text-[14px]" role="alert">
          {saveFailed ? t.start.saveError : t.start.error}
        </p>
      ) : null}

      <div className="cta-row mt-8">
        {step > 1 ? (
          <button
            type="button"
            onClick={() => setStep(step === 3 ? 2 : 1)}
            className="rounded-full border border-line px-5 text-[15px]"
          >
            {t.start.back}
          </button>
        ) : null}
        {step < 3 ? (
          <button
            type="button"
            disabled={!track}
            onClick={() => (step === 1 ? setStep(2) : leaveProfileStep())}
            className="rounded-full bg-ink px-5 text-[15px] text-white disabled:opacity-40"
          >
            {t.start.next}
          </button>
        ) : (
          <button
            type="button"
            disabled={pending}
            onClick={() => void submit()}
            className="rounded-full bg-ink px-5 text-[15px] text-white disabled:opacity-40"
          >
            {t.start.finish}
          </button>
        )}
      </div>
    </div>
  );
}

function Field({
  label,
  error,
  children,
}: {
  readonly label: string;
  readonly error: string | undefined;
  readonly children: (control: {
    readonly id: string;
    readonly "aria-invalid": boolean;
    readonly "aria-describedby": string | undefined;
  }) => ReactNode;
}) {
  const id = useId();
  const errorId = `${id}-error`;
  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-[13px] text-mute">
        {label}
      </label>
      {children({ id, "aria-invalid": Boolean(error), "aria-describedby": error ? errorId : undefined })}
      {error ? (
        <p id={errorId} className="mt-2 text-[13px]">
          {error}
        </p>
      ) : null}
    </div>
  );
}
