"use client";

import type { TransferCourseStatus } from "@opencollege/api-client";
import { useLanguage } from "@/features/language/language-provider";

export function CourseStatus({ status }: { readonly status: TransferCourseStatus }) {
  const { t } = useLanguage();
  const labels = {
    completed: t.transfer.completed,
    in_progress: t.transfer.inProgress,
    not_started: t.transfer.notStarted,
  };
  return (
    <span className="shrink-0 rounded-full bg-paper px-3 py-1 text-[12px] text-mute">{labels[status]}</span>
  );
}
