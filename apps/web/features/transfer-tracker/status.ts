import type { TransferCourseStatus, TransferTagStatus } from "@opencollege/api-client";

export const COURSE_STATUS_CYCLE: readonly TransferCourseStatus[] = [
  "not_started",
  "in_progress",
  "completed",
];

export function nextCourseStatus(current: TransferCourseStatus): TransferCourseStatus {
  const index = COURSE_STATUS_CYCLE.indexOf(current);
  const next = COURSE_STATUS_CYCLE[(index + 1) % COURSE_STATUS_CYCLE.length];
  return next ?? "not_started";
}

export function percent(done: number, total: number): number {
  if (total <= 0) {
    return 0;
  }
  return Math.min(100, Math.round((done / total) * 100));
}

export function tagTone(status: TransferTagStatus): string {
  if (status === "eligible") return "bg-ink text-white";
  if (status === "on_track") return "bg-ink/10 text-ink";
  if (status === "at_risk") return "bg-[#f5f5f7] text-ink";
  if (status === "not_eligible") return "border border-line text-ink";
  return "border border-line text-mute";
}
