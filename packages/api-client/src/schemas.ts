import {
  authSessionSchema,
  authUserSchema,
  counselorQuotaErrorSchema,
  localeSchema,
  localizedTextSchema,
  sourceCitationSchema,
  studentProfileSchema,
  tokenRefreshSchema,
} from "@opencollege/shared";
import { z } from "zod";

export const institutionSummarySchema = z.object({
  id: z.string(),
  slug: z.string(),
  name: localizedTextSchema,
  kind: z.enum(["university", "community_college"]),
  city: z.string(),
  state: z.string(),
  tracks: z.array(z.enum(["undergrad", "cc_transfer"])),
  tagParticipates: z.boolean(),
});

export const deadlineSchema = z.object({
  plan: z.enum(["EA", "ED", "REA", "RD", "UC"]),
  date: z.string(),
  citation: sourceCitationSchema,
});

export const requirementSchema = z.object({
  id: z.string(),
  title: localizedTextSchema,
  detail: localizedTextSchema,
  citation: sourceCitationSchema,
});

export const courseRequirementSchema = z.object({
  code: z.string(),
  title: localizedTextSchema,
  units: z.number(),
  area: z.string(),
  citation: sourceCitationSchema,
});

export const transferPathwaySchema = z.object({
  id: z.string(),
  collegeId: z.string(),
  universityId: z.string(),
  majorId: z.string(),
  tagEligible: z.boolean(),
  minTransferGpa: z.number(),
  competitiveMajorGpa: z.number(),
  requiredCourses: z.array(courseRequirementSchema),
  citation: sourceCitationSchema,
});

export const institutionDetailSchema = institutionSummarySchema.extend({
  overview: localizedTextSchema,
  internationalTuitionUsd: z.number().nullable(),
  aidNote: localizedTextSchema,
  deadlines: z.array(deadlineSchema),
  requirements: z.array(requirementSchema),
  visaChecklist: z.array(requirementSchema),
  pathways: z.array(transferPathwaySchema),
  citations: z.array(sourceCitationSchema),
});

export const explorerResponseSchema = z.object({
  institutions: z.array(institutionSummarySchema),
  pathways: z.array(transferPathwaySchema),
});

export const semesterPlanSchema = z.object({
  id: z.string(),
  label: localizedTextSchema,
  term: z.string(),
  items: z.array(localizedTextSchema),
});

export const eligibilityFindingSchema = z.object({
  id: z.string(),
  status: z.enum(["met", "gap", "watch"]),
  title: localizedTextSchema,
  detail: localizedTextSchema,
  citation: sourceCitationSchema,
});

export const schoolFitSchema = z.object({
  institutionId: z.string(),
  band: z.enum(["reach", "target", "safety"]),
  rationale: localizedTextSchema,
});

export const roadmapSchema = z.object({
  track: z.enum(["undergrad", "cc_transfer"]),
  headline: localizedTextSchema,
  semesters: z.array(semesterPlanSchema),
  findings: z.array(eligibilityFindingSchema),
  fits: z.array(schoolFitSchema),
  citations: z.array(sourceCitationSchema),
});

export const pricingPlanSchema = z.object({
  id: z.enum(["free", "monthly", "cycle"]),
  name: localizedTextSchema,
  priceUsd: z.number(),
  cadence: z.enum(["forever", "month", "year"]),
  summary: localizedTextSchema,
});

export const pricingResponseSchema = z.object({
  plans: z.array(pricingPlanSchema),
});

export const kbSourceStatusSchema = z.object({
  id: z.string(),
  name: z.string(),
  url: z.string(),
  cycleYear: z.string(),
  lastFetchedAt: z.string().nullable(),
  contentHash: z.string().nullable(),
  diffStatus: z.enum(["unchanged", "changed", "new", "error"]),
  confidence: z.number().nullable(),
  publishState: z.enum(["published", "review", "rejected"]),
});

export const kbStatusResponseSchema = z.object({
  sources: z.array(kbSourceStatusSchema),
  lastRunAt: z.string().nullable(),
});

export const counselorRequestSchema = z.object({
  message: z.string().min(1),
  locale: z.enum(["en", "zh-Hans"]),
  profile: studentProfileSchema.optional(),
});

export const counselorCitationSchema = sourceCitationSchema;

export const counselorResponseSchema = z.object({
  answer: z.string(),
  mode: z.enum(["llm", "grounded"]),
  citations: z.array(counselorCitationSchema),
});

export const majorSchema = z.object({
  id: z.string(),
  name: localizedTextSchema,
});

export const majorsResponseSchema = z.object({
  majors: z.array(majorSchema),
});

export const savedProfileResponseSchema = z.object({
  id: z.string().min(1),
  user_id: z.string().nullable(),
  profile: studentProfileSchema,
});

export const transferCourseStatusSchema = z.enum(["not_started", "in_progress", "completed"]);
export const transferTagStatusSchema = z.enum([
  "eligible",
  "on_track",
  "at_risk",
  "not_eligible",
  "not_offered",
]);
export const transferUnitSystemSchema = z.enum(["semester", "quarter"]);
export const transferPrioritySchema = z.enum(["required", "strongly_recommended"]);

export const transferCitationSchema = sourceCitationSchema;

export const transferCourseStatusValueSchema = z.object({
  status: transferCourseStatusSchema,
  grade: z.string().nullable().optional(),
});

export const transferCollegeOptionSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  city: z.string().min(1),
  unit_system: transferUnitSystemSchema,
  citation: transferCitationSchema,
});

export const transferCampusOptionSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  kind: z.enum(["uc", "csu"]),
  tag_participates: z.boolean(),
  citation: transferCitationSchema,
});

export const transferMajorOptionSchema = z.object({
  slug: z.string().min(1),
  name: localizedTextSchema,
});

export const transferCalGetcAreaMetaSchema = z.object({
  id: z.string().min(1),
  code: z.string().min(1),
  title: localizedTextSchema,
  semester_units: z.number(),
  quarter_units: z.number(),
  course_count: z.number().int(),
  counts_toward_eleven: z.boolean(),
  citation: transferCitationSchema,
});

export const transferTrackerOptionsSchema = z.object({
  community_colleges: z.array(transferCollegeOptionSchema),
  majors: z.array(transferMajorOptionSchema),
  campuses: z.array(transferCampusOptionSchema),
  cal_getc_areas: z.array(transferCalGetcAreaMetaSchema),
  citations: z.array(transferCitationSchema),
});

export const articulatedCourseSchema = z.object({
  code: z.string().min(1),
  title: localizedTextSchema,
  units: z.number(),
});

export const majorPrepItemSchema = z.object({
  id: z.string().min(1),
  title: localizedTextSchema,
  priority: transferPrioritySchema,
  courses: z.array(articulatedCourseSchema),
  status: transferCourseStatusSchema,
  grade: z.string().nullable(),
  citation: transferCitationSchema,
});

export const calGetcAreaProgressSchema = z.object({
  id: z.string().min(1),
  code: z.string().min(1),
  title: localizedTextSchema,
  semester_units: z.number(),
  quarter_units: z.number(),
  status: transferCourseStatusSchema,
  counts_toward_eleven: z.boolean(),
  citation: transferCitationSchema,
});

export const tagReasonSchema = z.object({
  code: z.string().min(1),
  message: localizedTextSchema,
});

export const tagEvaluationSchema = z.object({
  campus_id: z.string().min(1),
  campus_name: localizedTextSchema,
  status: transferTagStatusSchema,
  gpa_floor: z.number().nullable(),
  reasons: z.array(tagReasonSchema),
  citation: transferCitationSchema,
});

export const transferProgressMetricsSchema = z.object({
  transferable_units_completed: z.number(),
  transferable_units_target: z.number(),
  transferable_units_target_native: z.number(),
  major_prep_completed: z.number().int(),
  major_prep_total: z.number().int(),
  cal_getc_completed: z.number().int(),
  cal_getc_total: z.number().int(),
  cal_getc_lab_completed: z.boolean(),
});

export const transferTrackerPlanSchema = z.object({
  profile_id: z.string().nullable(),
  cc_id: z.string().min(1),
  major_slug: z.string().min(1),
  target_school_ids: z.array(z.string().min(1)),
  current_gpa: z.number(),
  completed_transferable_units: z.number(),
  unit_system: transferUnitSystemSchema,
  english_completed_count: z.number().int(),
  math_completed: z.boolean(),
  course_statuses: z.record(transferCourseStatusValueSchema),
  cal_getc_statuses: z.record(transferCourseStatusValueSchema),
  metrics: transferProgressMetricsSchema,
  major_prep: z.array(majorPrepItemSchema),
  cal_getc: z.array(calGetcAreaProgressSchema),
  tag_evaluations: z.array(tagEvaluationSchema),
  citations: z.array(transferCitationSchema),
});

export const saveTransferProgressRequestSchema = z.object({
  profile_id: z.string().min(1).optional(),
  cc_id: z.string().min(1),
  major_slug: z.string().min(1),
  target_school_ids: z.array(z.string().min(1)).min(1),
  current_gpa: z.number().min(0).max(4),
  completed_transferable_units: z.number().min(0).max(200),
  english_completed_count: z.number().int().min(0).max(2).optional(),
  math_completed: z.boolean().optional(),
  course_statuses: z.record(transferCourseStatusValueSchema),
  cal_getc_statuses: z.record(transferCourseStatusValueSchema),
});

export const googleLoginRequestSchema = z.object({
  id_token: z.string().min(1),
  claim_profile_id: z.string().min(1).max(36).optional(),
  preferred_locale: localeSchema.optional(),
});

export {
  authSessionSchema,
  authUserSchema,
  counselorQuotaErrorSchema,
  tokenRefreshSchema,
};

export type InstitutionSummaryDto = z.infer<typeof institutionSummarySchema>;
export type InstitutionDetailDto = z.infer<typeof institutionDetailSchema>;
export type ExplorerResponseDto = z.infer<typeof explorerResponseSchema>;
export type TransferPathwayDto = z.infer<typeof transferPathwaySchema>;
export type RoadmapDto = z.infer<typeof roadmapSchema>;
export type PricingResponseDto = z.infer<typeof pricingResponseSchema>;
export type KbStatusResponseDto = z.infer<typeof kbStatusResponseSchema>;
export type CounselorResponseDto = z.infer<typeof counselorResponseSchema>;
export type MajorsResponseDto = z.infer<typeof majorsResponseSchema>;
export type SavedProfileResponseDto = z.infer<typeof savedProfileResponseSchema>;
export type TransferTrackerOptionsDto = z.infer<typeof transferTrackerOptionsSchema>;
export type TransferTrackerPlanDto = z.infer<typeof transferTrackerPlanSchema>;
export type SaveTransferProgressRequestDto = z.infer<typeof saveTransferProgressRequestSchema>;
export type TransferCourseStatus = z.infer<typeof transferCourseStatusSchema>;
export type TransferTagStatus = z.infer<typeof transferTagStatusSchema>;
export type MajorPrepItemDto = z.infer<typeof majorPrepItemSchema>;
export type CalGetcAreaProgressDto = z.infer<typeof calGetcAreaProgressSchema>;
export type TagEvaluationDto = z.infer<typeof tagEvaluationSchema>;
export type GoogleLoginRequestDto = z.infer<typeof googleLoginRequestSchema>;
export type AuthSessionDto = z.infer<typeof authSessionSchema>;
export type AuthUserDto = z.infer<typeof authUserSchema>;
export type TokenRefreshDto = z.infer<typeof tokenRefreshSchema>;
export type CounselorQuotaErrorDto = z.infer<typeof counselorQuotaErrorSchema>;
