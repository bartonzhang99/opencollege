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

// Limits in request schemas match the API. contract.test.ts fails when they differ.
export const COUNSELOR_MESSAGE_MAX_LENGTH = 4000;

const profileIdSchema = z.string().min(1).max(36);
const catalogIdSchema = z.string().min(1).max(64);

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
  message: z.string().min(1).max(COUNSELOR_MESSAGE_MAX_LENGTH),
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
  grade: z.string().max(8).nullable().optional(),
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
  profile_id: profileIdSchema.optional(),
  cc_id: catalogIdSchema,
  major_slug: catalogIdSchema,
  target_school_ids: z.array(z.string().min(1)).min(1),
  current_gpa: z.number().min(0).max(4),
  completed_transferable_units: z.number().min(0).max(200),
  english_completed_count: z.number().int().min(0).max(2).optional(),
  math_completed: z.boolean().optional(),
  course_statuses: z.record(transferCourseStatusValueSchema),
  cal_getc_statuses: z.record(transferCourseStatusValueSchema),
});

export const applicationPlanPathwaySchema = z.enum(["direct_undergrad", "ca_cc_transfer"]);
export const applicationPlanTaskStatusSchema = z.enum(["todo", "in_progress", "done"]);
export const applicationPlanSchoolKindSchema = z.enum(["uc", "csu", "private"]);
export const applicationPlanTimelineKeySchema = z.enum([
  "summer",
  "september",
  "october",
  "november",
  "december",
  "january",
  "spring",
  "visa",
]);

export const applicationPlanTaskSchema = z.object({
  id: z.string().min(1),
  school_id: z.string().nullable(),
  template_key: z.string().nullable(),
  title: localizedTextSchema,
  description: localizedTextSchema,
  status: applicationPlanTaskStatusSchema,
  due_date: z.string().nullable(),
  notes: z.string(),
  citation: sourceCitationSchema.nullable(),
  sort_order: z.number().int(),
  is_custom: z.boolean(),
  estimated_hours: z.number().nullable(),
});

export const applicationPlanMajorOptionSchema = z.object({
  slug: z.string().min(1),
  name: localizedTextSchema,
});

export const applicationPlanSchoolOptionSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  kind: applicationPlanSchoolKindSchema,
  tag_participates: z.boolean(),
  pathways: z.array(applicationPlanPathwaySchema),
  citation: sourceCitationSchema,
});

export const applicationPlanCollegeOptionSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  citation: sourceCitationSchema,
});

export const applicationPlanOptionsSchema = z.object({
  pathways: z.array(applicationPlanPathwaySchema),
  entry_terms: z.array(z.string().min(1)),
  majors: z.array(applicationPlanMajorOptionSchema),
  schools: z.array(applicationPlanSchoolOptionSchema),
  community_colleges: z.array(applicationPlanCollegeOptionSchema),
});

export const applicationPlanSchoolSummarySchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  kind: applicationPlanSchoolKindSchema,
  tag_participates: z.boolean(),
  application_deadline: z.string().nullable(),
  readiness_pct: z.number(),
  completed_count: z.number().int(),
  total_count: z.number().int(),
  pathway_badge: localizedTextSchema,
  citation: sourceCitationSchema,
  tasks: z.array(applicationPlanTaskSchema),
});

export const applicationPlanTimelineGroupSchema = z.object({
  key: applicationPlanTimelineKeySchema,
  label: localizedTextSchema,
  completed_count: z.number().int(),
  total_count: z.number().int(),
  tasks: z.array(applicationPlanTaskSchema),
});

export const applicationPlanTransferLinkSchema = z.object({
  present: z.boolean(),
  href: z.string().min(1),
  cc_id: z.string().nullable().optional(),
  major_slug: z.string().nullable().optional(),
  transferable_units_completed: z.number().nullable().optional(),
  transferable_units_target: z.number().nullable().optional(),
  major_prep_completed: z.number().int().nullable().optional(),
  major_prep_total: z.number().int().nullable().optional(),
  cal_getc_completed: z.number().int().nullable().optional(),
  cal_getc_total: z.number().int().nullable().optional(),
});

export const applicationPlanSummarySchema = z.object({
  overall_readiness_pct: z.number(),
  completed_count: z.number().int(),
  total_count: z.number().int(),
  next_up: z.array(applicationPlanTaskSchema),
  timeline_groups: z.array(applicationPlanTimelineGroupSchema),
  schools: z.array(applicationPlanSchoolSummarySchema),
  transfer_tracker: applicationPlanTransferLinkSchema.nullable(),
});

export const applicationPlanSchema = z.object({
  has_plan: z.boolean(),
  profile_id: z.string().nullable(),
  pathway: applicationPlanPathwaySchema.nullable(),
  entry_term: z.string().nullable(),
  major_slug: z.string().nullable(),
  target_school_ids: z.array(z.string()),
  cc_id: z.string().nullable(),
  tasks: z.array(applicationPlanTaskSchema),
  summary: applicationPlanSummarySchema.nullable(),
  options: applicationPlanOptionsSchema,
  citations: z.array(sourceCitationSchema),
});

export const setupApplicationPlanRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  pathway: applicationPlanPathwaySchema,
  entry_term: z.string().min(1).max(32),
  major_slug: catalogIdSchema,
  target_school_ids: z.array(z.string().min(1)).min(1).max(5),
  cc_id: catalogIdSchema.optional(),
});

export const updateApplicationPlanTaskRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  status: applicationPlanTaskStatusSchema.optional(),
  title: z.string().min(1).max(240).optional(),
  due_date: z.string().min(1).optional(),
  notes: z.string().max(4000).optional(),
  estimated_hours: z.number().min(0).max(200).optional(),
});

export const createApplicationPlanTaskRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  title: z.string().min(1).max(240),
  school_id: catalogIdSchema.optional(),
  due_date: z.string().min(1).optional(),
  notes: z.string().max(4000).optional(),
  estimated_hours: z.number().min(0).max(200).optional(),
});

export const portfolioStageSchema = z.enum(["academics", "materials", "specifics", "submit"]);
export const portfolioScopeSchema = z.enum(["shared", "school", "submission"]);
export const portfolioTierSchema = z.enum(["reach", "match", "safety"]);
export const portfolioHeroStageSchema = z.enum([
  "getting_started",
  "making_progress",
  "strong_momentum",
  "ready_to_submit",
]);
export const portfolioSchoolStatusSchema = z.enum([
  "just_starting",
  "in_progress",
  "almost_ready",
  "ready",
]);
export const portfolioStageStateSchema = z.enum(["complete", "current", "upcoming"]);

export const portfolioSchoolProgressSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  kind: applicationPlanSchoolKindSchema,
  tier: portfolioTierSchema,
  highlight: localizedTextSchema,
  tag_participates: z.boolean(),
  deadline: z.string().nullable(),
  readiness_pct: z.number(),
  completed_count: z.number().int(),
  total_count: z.number().int(),
  status_key: portfolioSchoolStatusSchema,
  status: localizedTextSchema,
});

export const portfolioCardSchema = z.object({
  id: z.string().min(1),
  name: localizedTextSchema,
  pathway: applicationPlanPathwaySchema,
  entry_term: z.string().min(1),
  major_slug: z.string().min(1),
  cc_id: z.string().nullable(),
  readiness_pct: z.number(),
  completed_count: z.number().int(),
  total_count: z.number().int(),
  next_deadline: z.string().nullable(),
  schools: z.array(portfolioSchoolProgressSchema),
});

export const portfolioMilestoneSchema = z.object({
  key: z.string().min(1),
  title: localizedTextSchema,
  detail: localizedTextSchema,
  unlocked: z.boolean(),
});

export const portfolioHeroSchema = z.object({
  readiness_pct: z.number(),
  stage_key: portfolioHeroStageSchema,
  stage: localizedTextSchema,
  steps_completed: z.number().int(),
  steps_total: z.number().int(),
  streak_days: z.number().int(),
  milestones_reached: z.number().int(),
  milestones_total: z.number().int(),
});

export const portfolioQuickWinSchema = z.object({
  step_id: z.string().min(1),
  portfolio_id: z.string().min(1),
  portfolio_name: localizedTextSchema,
  title: localizedTextSchema,
  tip: localizedTextSchema,
  minutes: z.number().int(),
  schools_moved: z.number().int(),
  scope: portfolioScopeSchema,
  status: applicationPlanTaskStatusSchema,
  action: z.enum(["start", "mark_done"]),
});

export const portfolioTransferSnapshotSchema = z.object({
  present: z.boolean(),
  href: z.string().min(1),
  cc_id: z.string().nullable().optional(),
  major_slug: z.string().nullable().optional(),
  transferable_units_completed: z.number().nullable().optional(),
  transferable_units_target: z.number().nullable().optional(),
  major_prep_completed: z.number().int().nullable().optional(),
  major_prep_total: z.number().int().nullable().optional(),
  cal_getc_completed: z.number().int().nullable().optional(),
  cal_getc_total: z.number().int().nullable().optional(),
});

export const portfolioDashboardSchema = z.object({
  profile_id: z.string().nullable(),
  has_portfolios: z.boolean(),
  hero: portfolioHeroSchema,
  quick_win: portfolioQuickWinSchema.nullable(),
  portfolios: z.array(portfolioCardSchema),
  milestones: z.array(portfolioMilestoneSchema),
  transfer: portfolioTransferSnapshotSchema.nullable(),
  options: applicationPlanOptionsSchema,
});

export const portfolioStageProgressSchema = z.object({
  key: portfolioStageSchema,
  label: localizedTextSchema,
  completed_count: z.number().int(),
  total_count: z.number().int(),
  state: portfolioStageStateSchema,
});

export const portfolioStepSchema = z.object({
  id: z.string().min(1),
  portfolio_id: z.string().min(1),
  school_id: z.string().nullable(),
  school_name: localizedTextSchema.nullable(),
  template_key: z.string().nullable(),
  stage: portfolioStageSchema,
  scope: portfolioScopeSchema,
  title: localizedTextSchema,
  tip: localizedTextSchema,
  status: applicationPlanTaskStatusSchema,
  due_date: z.string().nullable(),
  minutes: z.number().int(),
  sort_order: z.number().int(),
  is_custom: z.boolean(),
  schools_moved: z.number().int(),
  source_label: z.string().nullable(),
  source_url: z.string().nullable(),
});

export const portfolioWorkspaceSchema = z.object({
  profile_id: z.string().min(1),
  portfolio: portfolioCardSchema,
  stages: z.array(portfolioStageProgressSchema),
  steps: z.array(portfolioStepSchema),
  milestones: z.array(portfolioMilestoneSchema),
  transfer: portfolioTransferSnapshotSchema.nullable(),
});

export const portfolioMutationSchema = z.object({
  dashboard: portfolioDashboardSchema,
  workspace: portfolioWorkspaceSchema.nullable(),
  notice: z.enum(["added", "already_present"]).nullable(),
  notice_name: localizedTextSchema.nullable(),
  unlocked_milestone_keys: z.array(z.string()),
});

export const PORTFOLIO_NAME_MAX_LENGTH = 80;
export const PORTFOLIO_STEP_TITLE_MAX_LENGTH = 240;
export const PORTFOLIO_SCHOOLS_MAX = 8;

export const createPortfolioRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  name: z.string().min(1).max(PORTFOLIO_NAME_MAX_LENGTH),
  pathway: applicationPlanPathwaySchema,
  entry_term: z.string().min(1).max(32),
  major_slug: catalogIdSchema,
  school_ids: z.array(z.string().min(1)).min(1).max(PORTFOLIO_SCHOOLS_MAX),
  cc_id: catalogIdSchema.optional(),
});

export const renamePortfolioRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  name: z.string().min(1).max(PORTFOLIO_NAME_MAX_LENGTH),
});

export const addPortfolioSchoolRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  school_id: catalogIdSchema,
});

export const addSchoolToPortfolioRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  school_id: catalogIdSchema,
  portfolio_id: z.string().min(1).max(36).optional(),
});

export const updatePortfolioStepRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  status: applicationPlanTaskStatusSchema,
});

export const createPortfolioStepRequestSchema = z.object({
  profile_id: profileIdSchema.optional(),
  title: z.string().min(1).max(PORTFOLIO_STEP_TITLE_MAX_LENGTH),
  scope: portfolioScopeSchema,
  stage: portfolioStageSchema,
  school_id: catalogIdSchema.optional(),
  minutes: z.number().int().min(5).max(180).optional(),
  due_date: z.string().min(1).optional(),
});

export const googleLoginRequestSchema = z.object({
  id_token: z.string().min(1),
  claim_profile_id: z.string().min(1).max(36).optional(),
  preferred_locale: localeSchema.optional(),
});

const emailCodeSchema = z.string().min(8).max(8).regex(/^[0-9]+$/);

export const verifyEmailRequestSchema = z.object({ code: emailCodeSchema });

export const forgotPasswordRequestSchema = z.object({ email: z.string().email() });

export const resetPasswordRequestSchema = z.object({
  email: z.string().email(),
  code: emailCodeSchema,
  new_password: z.string().min(8).max(128),
  claim_profile_id: z.string().min(1).max(36).optional(),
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
export type ApplicationPlanDto = z.infer<typeof applicationPlanSchema>;
export type ApplicationPlanTaskDto = z.infer<typeof applicationPlanTaskSchema>;
export type ApplicationPlanTaskStatus = z.infer<typeof applicationPlanTaskStatusSchema>;
export type ApplicationPlanPathway = z.infer<typeof applicationPlanPathwaySchema>;
export type ApplicationPlanSchoolSummaryDto = z.infer<typeof applicationPlanSchoolSummarySchema>;
export type SetupApplicationPlanRequestDto = z.infer<typeof setupApplicationPlanRequestSchema>;
export type UpdateApplicationPlanTaskRequestDto = z.infer<typeof updateApplicationPlanTaskRequestSchema>;
export type CreateApplicationPlanTaskRequestDto = z.infer<typeof createApplicationPlanTaskRequestSchema>;
export type PortfolioDashboardDto = z.infer<typeof portfolioDashboardSchema>;
export type PortfolioWorkspaceDto = z.infer<typeof portfolioWorkspaceSchema>;
export type PortfolioMutationDto = z.infer<typeof portfolioMutationSchema>;
export type PortfolioCardDto = z.infer<typeof portfolioCardSchema>;
export type PortfolioStepDto = z.infer<typeof portfolioStepSchema>;
export type PortfolioQuickWinDto = z.infer<typeof portfolioQuickWinSchema>;
export type CreatePortfolioRequestDto = z.infer<typeof createPortfolioRequestSchema>;
export type RenamePortfolioRequestDto = z.infer<typeof renamePortfolioRequestSchema>;
export type AddPortfolioSchoolRequestDto = z.infer<typeof addPortfolioSchoolRequestSchema>;
export type AddSchoolToPortfolioRequestDto = z.infer<typeof addSchoolToPortfolioRequestSchema>;
export type UpdatePortfolioStepRequestDto = z.infer<typeof updatePortfolioStepRequestSchema>;
export type CreatePortfolioStepRequestDto = z.infer<typeof createPortfolioStepRequestSchema>;
export type GoogleLoginRequestDto = z.infer<typeof googleLoginRequestSchema>;
export type VerifyEmailRequestDto = z.infer<typeof verifyEmailRequestSchema>;
export type ForgotPasswordRequestDto = z.infer<typeof forgotPasswordRequestSchema>;
export type ResetPasswordRequestDto = z.infer<typeof resetPasswordRequestSchema>;
export type AuthSessionDto = z.infer<typeof authSessionSchema>;
export type AuthUserDto = z.infer<typeof authUserSchema>;
export type TokenRefreshDto = z.infer<typeof tokenRefreshSchema>;
export type CounselorQuotaErrorDto = z.infer<typeof counselorQuotaErrorSchema>;
