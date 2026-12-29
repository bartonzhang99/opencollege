import {
  studentProfileSchema,
  type EnglishProficiency,
  type StudentProfile,
  type Track,
} from "@opencollege/shared";

/** Every answer as typed. An empty string means the student has not answered. */
export type ProfileForm = {
  readonly grade: string;
  readonly gpa: string;
  readonly major: string;
  readonly englishKind: EnglishProficiency["kind"] | "";
  readonly score: string;
  readonly budget: string;
  readonly collegeId: string;
  readonly majorGpa: string;
  readonly units: string;
  readonly courses: string;
  readonly targets: readonly string[];
};

export type ProfileField = keyof ProfileForm;

export type FieldProblem =
  | { readonly kind: "required" | "notNumber" }
  | { readonly kind: "tooLow" | "tooHigh"; readonly limit: number };

export type ProfileProblems = Partial<Record<ProfileField, FieldProblem>>;

export const EMPTY_PROFILE_FORM: ProfileForm = {
  grade: "",
  gpa: "",
  major: "",
  englishKind: "",
  score: "",
  budget: "",
  collegeId: "",
  majorGpa: "",
  units: "",
  courses: "",
  targets: [],
};

const FIELD_BY_PATH: Readonly<Record<string, ProfileField>> = {
  currentGrade: "grade",
  gpa: "gpa",
  intendedMajor: "major",
  english: "englishKind",
  "english.score": "score",
  annualBudgetUsd: "budget",
  collegeId: "collegeId",
  majorGpa: "majorGpa",
  completedUnits: "units",
  completedCourseCodes: "courses",
  targetSchoolIds: "targets",
};

// Blank must not become 0, which is a valid GPA.
const toNumber = (text: string) => (text.trim() === "" ? undefined : Number(text));

function toCandidate(track: Track, form: ProfileForm): unknown {
  const common = {
    track,
    gpa: toNumber(form.gpa),
    intendedMajor: form.major,
    targetSchoolIds: form.targets,
  };
  if (track === "undergrad") {
    return {
      ...common,
      currentGrade: toNumber(form.grade),
      english:
        form.englishKind === ""
          ? undefined
          : form.englishKind === "none"
            ? { kind: "none" }
            : { kind: form.englishKind, score: toNumber(form.score) },
      annualBudgetUsd: toNumber(form.budget),
    };
  }
  return {
    ...common,
    collegeId: form.collegeId,
    majorGpa: toNumber(form.majorGpa),
    completedUnits: toNumber(form.units),
    completedCourseCodes: form.courses
      .split(",")
      .map((code) => code.trim())
      .filter(Boolean),
  };
}

/** Checks the answers with the shared profile schema, so the limits live in one place. */
export function readProfileForm(
  track: Track,
  form: ProfileForm,
):
  | { readonly profile: StudentProfile; readonly problems: null }
  | { readonly profile: null; readonly problems: ProfileProblems } {
  const parsed = studentProfileSchema.safeParse(toCandidate(track, form));
  if (parsed.success) {
    return { profile: parsed.data, problems: null };
  }
  const problems: ProfileProblems = {};
  for (const issue of parsed.error.issues) {
    const field = FIELD_BY_PATH[issue.path.join(".")] ?? FIELD_BY_PATH[String(issue.path[0])];
    if (!field || problems[field]) {
      continue;
    }
    const answer = form[field];
    if (typeof answer === "string" && answer.trim() === "") {
      problems[field] = { kind: "required" };
    } else if (issue.code === "too_small") {
      problems[field] = { kind: "tooLow", limit: Number(issue.minimum) };
    } else if (issue.code === "too_big") {
      problems[field] = { kind: "tooHigh", limit: Number(issue.maximum) };
    } else {
      problems[field] = { kind: "notNumber" };
    }
  }
  return { profile: null, problems };
}
