import type { SaveTransferProgressRequestDto, TransferTrackerPlanDto } from "@opencollege/api-client";
import { nextCourseStatus } from "./status";

/** Moves one major preparation course to its next status. */
export function cycleCourse(plan: TransferTrackerPlanDto, courseId: string): TransferTrackerPlanDto {
  const course = plan.major_prep.find((row) => row.id === courseId);
  if (!course) {
    return plan;
  }
  const status = nextCourseStatus(course.status);
  const majorPrep = plan.major_prep.map((row) => (row.id === courseId ? { ...row, status } : row));
  return {
    ...plan,
    course_statuses: {
      ...plan.course_statuses,
      [courseId]: { ...plan.course_statuses[courseId], status },
    },
    major_prep: majorPrep,
    metrics: {
      ...plan.metrics,
      major_prep_completed: majorPrep.filter(
        (row) => row.priority === "required" && row.status === "completed",
      ).length,
    },
  };
}

/** Moves one Cal-GETC area to its next status, with the English, math and lab progress it affects. */
export function cycleCalGetcArea(plan: TransferTrackerPlanDto, areaId: string): TransferTrackerPlanDto {
  const area = plan.cal_getc.find((row) => row.id === areaId);
  if (!area) {
    return plan;
  }
  const status = nextCourseStatus(area.status);
  const areas = plan.cal_getc.map((row) => (row.id === areaId ? { ...row, status } : row));
  const isDone = (id: string) => areas.some((row) => row.id === id && row.status === "completed");
  return {
    ...plan,
    cal_getc_statuses: {
      ...plan.cal_getc_statuses,
      [areaId]: { ...plan.cal_getc_statuses[areaId], status },
    },
    cal_getc: areas,
    english_completed_count: Number(isDone("1A")) + Number(isDone("1B")),
    math_completed: isDone("2"),
    metrics: {
      ...plan.metrics,
      cal_getc_completed: areas.filter(
        (row) => row.counts_toward_eleven && row.status === "completed",
      ).length,
      cal_getc_lab_completed:
        areaId === "5C" ? status === "completed" : plan.metrics.cal_getc_lab_completed,
    },
  };
}

/** Uses the newly loaded college, major and targets, with progress that may not be saved yet. */
export function keepProgress(
  loaded: TransferTrackerPlanDto,
  current: TransferTrackerPlanDto,
): TransferTrackerPlanDto {
  return {
    ...loaded,
    current_gpa: current.current_gpa,
    completed_transferable_units: current.completed_transferable_units,
    english_completed_count: current.english_completed_count,
    math_completed: current.math_completed,
    course_statuses: current.course_statuses,
    cal_getc_statuses: current.cal_getc_statuses,
  };
}

export function toSaveRequest(
  plan: TransferTrackerPlanDto,
  profileId: string | null,
): SaveTransferProgressRequestDto {
  return {
    ...(profileId ? { profile_id: profileId } : {}),
    cc_id: plan.cc_id,
    major_slug: plan.major_slug,
    target_school_ids: plan.target_school_ids,
    current_gpa: plan.current_gpa,
    completed_transferable_units: plan.completed_transferable_units,
    english_completed_count: plan.english_completed_count,
    math_completed: plan.math_completed,
    course_statuses: plan.course_statuses,
    cal_getc_statuses: plan.cal_getc_statuses,
  };
}
