export type Locale = "en" | "zh-Hans";

export type Track = "undergrad" | "cc_transfer";

export type InstitutionKind = "university" | "community_college";

export type LocalizedText = {
  readonly en: string;
  readonly "zh-Hans": string;
};

export type SourceCitation = {
  readonly sourceName: string;
  readonly sourceUrl: string;
  readonly cycleYear: string;
  readonly lastVerified: string;
  readonly snippet: string;
};

export type EnglishProficiency =
  | { readonly kind: "toefl"; readonly score: number }
  | { readonly kind: "ielts"; readonly score: number }
  | { readonly kind: "duolingo"; readonly score: number }
  | { readonly kind: "none" };

export type UndergradProfile = {
  readonly track: "undergrad";
  readonly currentGrade: 9 | 10 | 11 | 12;
  readonly gpa: number;
  readonly intendedMajor: string;
  readonly english: EnglishProficiency;
  readonly annualBudgetUsd: number;
  readonly targetSchoolIds: readonly string[];
};

export type CcTransferProfile = {
  readonly track: "cc_transfer";
  readonly collegeId: string;
  readonly gpa: number;
  readonly majorGpa: number;
  readonly completedUnits: number;
  readonly completedCourseCodes: readonly string[];
  readonly intendedMajor: string;
  readonly targetSchoolIds: readonly string[];
};

export type StudentProfile = UndergradProfile | CcTransferProfile;

export type FitBand = "reach" | "target" | "safety";

export type ApplicationPlan = "EA" | "ED" | "REA" | "RD" | "UC";

export type Deadline = {
  readonly plan: ApplicationPlan;
  readonly date: string;
  readonly citation: SourceCitation;
};

export type InstitutionSummary = {
  readonly id: string;
  readonly slug: string;
  readonly name: LocalizedText;
  readonly kind: InstitutionKind;
  readonly city: string;
  readonly state: string;
  readonly tracks: readonly Track[];
  readonly tagParticipates: boolean;
};

export type CourseRequirement = {
  readonly code: string;
  readonly title: LocalizedText;
  readonly units: number;
  readonly area: string;
  readonly citation: SourceCitation;
};

export type TransferPathway = {
  readonly id: string;
  readonly collegeId: string;
  readonly universityId: string;
  readonly majorId: string;
  readonly tagEligible: boolean;
  readonly minTransferGpa: number;
  readonly competitiveMajorGpa: number;
  readonly requiredCourses: readonly CourseRequirement[];
  readonly citation: SourceCitation;
};

export type SemesterPlan = {
  readonly id: string;
  readonly label: LocalizedText;
  readonly term: string;
  readonly items: readonly LocalizedText[];
};

export type EligibilityFinding = {
  readonly id: string;
  readonly status: "met" | "gap" | "watch";
  readonly title: LocalizedText;
  readonly detail: LocalizedText;
  readonly citation: SourceCitation;
};

export type SchoolFit = {
  readonly institutionId: string;
  readonly band: FitBand;
  readonly rationale: LocalizedText;
};

export type Roadmap = {
  readonly track: Track;
  readonly headline: LocalizedText;
  readonly semesters: readonly SemesterPlan[];
  readonly findings: readonly EligibilityFinding[];
  readonly fits: readonly SchoolFit[];
  readonly citations: readonly SourceCitation[];
};

export type PricingPlanId = "free" | "monthly" | "cycle";

export type PricingPlan = {
  readonly id: PricingPlanId;
  readonly name: LocalizedText;
  readonly priceUsd: number;
  readonly cadence: "forever" | "month" | "year";
  readonly summary: LocalizedText;
};

export type KbDiffStatus = "unchanged" | "changed" | "new" | "error";

export type KbPublishState = "published" | "review" | "rejected";

export type KbSourceStatus = {
  readonly id: string;
  readonly name: string;
  readonly url: string;
  readonly cycleYear: string;
  readonly lastFetchedAt: string | null;
  readonly contentHash: string | null;
  readonly diffStatus: KbDiffStatus;
  readonly confidence: number | null;
  readonly publishState: KbPublishState;
};

export function localize(text: LocalizedText, locale: Locale): string {
  return text[locale];
}

export function isUndergradProfile(
  profile: StudentProfile,
): profile is UndergradProfile {
  return profile.track === "undergrad";
}

export function isCcTransferProfile(
  profile: StudentProfile,
): profile is CcTransferProfile {
  return profile.track === "cc_transfer";
}
