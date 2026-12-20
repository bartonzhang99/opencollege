"use client";

import type { InstitutionSummaryDto } from "@opencollege/api-client";
import {
  localize,
  parseStudentProfile,
  type EnglishProficiency,
  type StudentProfile,
} from "@opencollege/shared";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { saveProfile, saveProfileId } from "@/lib/profile-store";
import { useLanguage } from "@/features/language/language-provider";

type Step = 1 | 2 | 3;
type TrackChoice = "undergrad" | "cc_transfer" | null;

export function OnboardingFlow() {
  const { t, locale } = useLanguage();
  const router = useRouter();
  const [step, setStep] = useState<Step>(1);
  const [track, setTrack] = useState<TrackChoice>(null);
  const [schools, setSchools] = useState<InstitutionSummaryDto[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [grade, setGrade] = useState<9 | 10 | 11 | 12>(11);
  const [gpa, setGpa] = useState("3.80");
  const [major, setMajor] = useState("computer-science");
  const [englishKind, setEnglishKind] = useState<EnglishProficiency["kind"]>("toefl");
  const [score, setScore] = useState("105");
  const [budget, setBudget] = useState("70000");
  const [collegeId, setCollegeId] = useState("de-anza");
  const [majorGpa, setMajorGpa] = useState("3.70");
  const [units, setUnits] = useState("45");
  const [courses, setCourses] = useState("MATH 1A, CIS 22A");
  const [targets, setTargets] = useState<string[]>(["uc-berkeley", "ucla"]);

  useEffect(() => {
    api()
      .explore()
      .then((result) => setSchools(result.institutions))
      .catch(() => setError(t.start.error));
  }, [t.start.error]);

  const universities = useMemo(
    () => schools.filter((school) => school.kind === "university"),
    [schools],
  );
  const colleges = useMemo(
    () => schools.filter((school) => school.kind === "community_college"),
    [schools],
  );

  const toggleTarget = (id: string) => {
    setTargets((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  };

  const submit = async () => {
    if (!track) {
      return;
    }
    const english: EnglishProficiency =
      englishKind === "none"
        ? { kind: "none" }
        : englishKind === "toefl"
          ? { kind: "toefl", score: Number(score) }
          : englishKind === "ielts"
            ? { kind: "ielts", score: Number(score) }
            : { kind: "duolingo", score: Number(score) };

    const raw: StudentProfile =
      track === "undergrad"
        ? {
            track: "undergrad",
            currentGrade: grade,
            gpa: Number(gpa),
            intendedMajor: major,
            english,
            annualBudgetUsd: Number(budget),
            targetSchoolIds: targets,
          }
        : {
            track: "cc_transfer",
            collegeId,
            gpa: Number(gpa),
            majorGpa: Number(majorGpa),
            completedUnits: Number(units),
            completedCourseCodes: courses
              .split(",")
              .map((item) => item.trim())
              .filter(Boolean),
            intendedMajor: major,
            targetSchoolIds: targets,
          };

    try {
      const profile = parseStudentProfile(raw);
      saveProfile(profile);
      try {
        const saved = await api().saveProfile(profile);
        saveProfileId(saved.id);
      } catch {
        // Keep try-first local access even if profile persistence is unavailable.
      }
      await api().roadmap(profile);
      router.push("/roadmap");
    } catch {
      setError(t.start.error);
    }
  };

  return (
    <div className="mx-auto w-full max-w-2xl px-5 py-10 fade-up md:py-16">
      <p className="text-[13px] text-mute">
        {step} / 3 · {step === 1 ? t.start.stepTrack : step === 2 ? t.start.stepProfile : t.start.stepGoals}
      </p>
      <h1 className="page-title mt-3">{t.start.title}</h1>
      <p className="mt-3 text-[15px] leading-7 text-mute">{t.start.subtitle}</p>

      {step === 1 ? (
        <div className="mt-8 grid gap-3">
          <button
            type="button"
            onClick={() => setTrack("undergrad")}
            className={`min-h-[56px] rounded-3xl border px-5 py-5 text-left text-[16px] ${track === "undergrad" ? "border-ink" : "border-line"}`}
          >
            {t.start.undergrad}
          </button>
          <button
            type="button"
            onClick={() => setTrack("cc_transfer")}
            className={`min-h-[56px] rounded-3xl border px-5 py-5 text-left text-[16px] ${track === "cc_transfer" ? "border-ink" : "border-line"}`}
          >
            {t.start.transfer}
          </button>
        </div>
      ) : null}

      {step === 2 && track === "undergrad" ? (
        <div className="mt-8 space-y-4">
          <Field label={t.start.grade}>
            <select
              value={grade}
              onChange={(event) => setGrade(Number(event.target.value) as 9 | 10 | 11 | 12)}
              className="field"
            >
              {[9, 10, 11, 12].map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t.start.gpa}>
            <input value={gpa} onChange={(event) => setGpa(event.target.value)} className="field" inputMode="decimal" />
          </Field>
          <Field label={t.start.major}>
            <MajorSelect value={major} onChange={setMajor} />
          </Field>
          <Field label={t.start.english}>
            <select
              value={englishKind}
              onChange={(event) => setEnglishKind(event.target.value as EnglishProficiency["kind"])}
              className="field"
            >
              <option value="none">{t.start.englishNone}</option>
              <option value="toefl">{t.start.toefl}</option>
              <option value="ielts">{t.start.ielts}</option>
              <option value="duolingo">{t.start.duolingo}</option>
            </select>
          </Field>
          {englishKind !== "none" ? (
            <Field label={t.start.score}>
              <input value={score} onChange={(event) => setScore(event.target.value)} className="field" inputMode="decimal" />
            </Field>
          ) : null}
          <Field label={t.start.budget}>
            <input value={budget} onChange={(event) => setBudget(event.target.value)} className="field" inputMode="numeric" />
          </Field>
        </div>
      ) : null}

      {step === 2 && track === "cc_transfer" ? (
        <div className="mt-8 space-y-4">
          <Field label={t.start.college}>
            <select value={collegeId} onChange={(event) => setCollegeId(event.target.value)} className="field">
              {colleges.map((college) => (
                <option key={college.id} value={college.id}>
                  {localize(college.name, locale)}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t.start.gpa}>
            <input value={gpa} onChange={(event) => setGpa(event.target.value)} className="field" inputMode="decimal" />
          </Field>
          <Field label={t.start.majorGpa}>
            <input value={majorGpa} onChange={(event) => setMajorGpa(event.target.value)} className="field" inputMode="decimal" />
          </Field>
          <Field label={t.start.units}>
            <input value={units} onChange={(event) => setUnits(event.target.value)} className="field" inputMode="numeric" />
          </Field>
          <Field label={t.start.courses}>
            <input value={courses} onChange={(event) => setCourses(event.target.value)} className="field" />
          </Field>
          <Field label={t.start.major}>
            <MajorSelect value={major} onChange={setMajor} />
          </Field>
        </div>
      ) : null}

      {step === 3 ? (
        <div className="mt-8">
          <p className="text-[13px] text-mute">{t.start.targets}</p>
          <div className="mt-3 grid gap-2">
            {universities
              .filter((school) => (track === "cc_transfer" ? school.id.startsWith("uc") : true))
              .map((school) => (
                <label
                  key={school.id}
                  className="flex min-h-[48px] items-center justify-between gap-3 rounded-2xl border border-line bg-white px-4 py-3 text-[16px]"
                >
                  <span className="min-w-0 break-words">{localize(school.name, locale)}</span>
                  <input
                    type="checkbox"
                    className="h-6 w-6 shrink-0 accent-ink"
                    checked={targets.includes(school.id)}
                    onChange={() => toggleTarget(school.id)}
                  />
                </label>
              ))}
          </div>
        </div>
      ) : null}

      {error ? <p className="mt-6 text-[13px] text-mute">{error}</p> : null}

      <div className="cta-row mt-8">
        {step > 1 ? (
          <button
            type="button"
            onClick={() => setStep((step - 1) as Step)}
            className="rounded-full border border-line px-5 text-[15px]"
          >
            {t.start.back}
          </button>
        ) : null}
        {step < 3 ? (
          <button
            type="button"
            disabled={step === 1 && !track}
            onClick={() => setStep((step + 1) as Step)}
            className="rounded-full bg-ink px-5 text-[15px] text-white disabled:opacity-40"
          >
            {t.start.next}
          </button>
        ) : (
          <button
            type="button"
            onClick={() => void submit()}
            className="rounded-full bg-ink px-5 text-[15px] text-white"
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
  children,
}: {
  readonly label: string;
  readonly children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-2 block text-[13px] text-mute">{label}</span>
      {children}
    </label>
  );
}

function MajorSelect({
  value,
  onChange,
}: {
  readonly value: string;
  readonly onChange: (value: string) => void;
}) {
  const { t } = useLanguage();
  return (
    <select value={value} onChange={(event) => onChange(event.target.value)} className="field">
      <option value="computer-science">{t.majors["computer-science"]}</option>
      <option value="economics">{t.majors.economics}</option>
      <option value="data-science">{t.majors["data-science"]}</option>
    </select>
  );
}
