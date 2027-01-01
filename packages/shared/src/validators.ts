import { z } from "zod";

export const localeSchema = z.enum(["en", "zh-Hans"]);

export const planTierSchema = z.enum(["free", "pro_monthly", "cycle_pass"]);

export const authUserSchema = z.object({
  id: z.string().min(1),
  email: z.string().email(),
  email_verified: z.boolean(),
  display_name: z.string().nullable(),
  preferred_locale: localeSchema,
  plan_tier: planTierSchema,
  counselor_queries_used: z.number().int().min(0),
  counselor_quota_limit: z.number().int().nullable(),
  profile_id: z.string().nullable(),
  is_active: z.boolean(),
  created_at: z.string().min(1),
});

export const authSessionSchema = z.object({
  user: authUserSchema,
  access_token: z.string().min(1),
  refresh_token: z.string().min(1),
  token_type: z.literal("bearer"),
});

export const tokenRefreshSchema = z.object({
  access_token: z.string().min(1),
  refresh_token: z.string().min(1),
  token_type: z.literal("bearer"),
});

export const counselorQuotaErrorSchema = z.object({
  code: z.literal("counselor_quota_exceeded"),
  message: z.string().min(1),
  plan_tier: z.union([planTierSchema, z.literal("anonymous")]),
  counselor_queries_used: z.number().int().min(0),
  counselor_quota_limit: z.number().int().min(0),
  upgrade_required: z.boolean(),
});

export const localizedTextSchema = z.object({
  en: z.string().min(1),
  "zh-Hans": z.string().min(1),
});

export const sourceCitationSchema = z.object({
  sourceName: z.string().min(1),
  sourceUrl: z.string().url(),
  cycleYear: z.string().min(1),
  lastVerified: z.string().min(1),
  snippet: z.string().min(1),
  /** Set only on transfer courses and pathways: whether the link opens the exact ASSIST agreement. */
  agreementStatus: z.enum(["linked", "unverified"]).nullish(),
});

export const englishProficiencySchema = z.discriminatedUnion("kind", [
  z.object({ kind: z.literal("toefl"), score: z.number().min(0).max(120) }),
  z.object({ kind: z.literal("ielts"), score: z.number().min(0).max(9) }),
  z.object({ kind: z.literal("duolingo"), score: z.number().min(10).max(160) }),
  z.object({ kind: z.literal("none") }),
]);

export const undergradProfileSchema = z.object({
  track: z.literal("undergrad"),
  currentGrade: z.union([
    z.literal(9),
    z.literal(10),
    z.literal(11),
    z.literal(12),
  ]),
  gpa: z.number().min(0).max(4.5),
  intendedMajor: z.string().min(1),
  english: englishProficiencySchema,
  annualBudgetUsd: z.number().min(0),
  targetSchoolIds: z.array(z.string().min(1)),
});

export const ccTransferProfileSchema = z.object({
  track: z.literal("cc_transfer"),
  collegeId: z.string().min(1),
  gpa: z.number().min(0).max(4.0),
  majorGpa: z.number().min(0).max(4.0),
  completedUnits: z.number().min(0).max(120),
  completedCourseCodes: z.array(z.string().min(1)),
  intendedMajor: z.string().min(1),
  targetSchoolIds: z.array(z.string().min(1)),
});

export const studentProfileSchema = z.discriminatedUnion("track", [
  undergradProfileSchema,
  ccTransferProfileSchema,
]);

export type ParsedStudentProfile = z.infer<typeof studentProfileSchema>;

export function parseStudentProfile(input: unknown): ParsedStudentProfile {
  return studentProfileSchema.parse(input);
}

export function parseLocale(input: unknown): z.infer<typeof localeSchema> {
  return localeSchema.parse(input);
}
