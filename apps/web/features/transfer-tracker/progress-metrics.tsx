"use client";

import type { TransferTrackerPlanDto } from "@opencollege/api-client";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";
import { fill } from "@/lib/fill";
import { percent } from "./status";

export function ProgressMetrics({ plan }: { readonly plan: TransferTrackerPlanDto }) {
  const { t } = useLanguage();
  const { metrics } = plan;
  return (
    <section className="mt-8 grid gap-3 sm:grid-cols-3">
      <MetricCard
        label={t.transfer.metricUnits}
        done={plan.completed_transferable_units}
        total={metrics.transferable_units_target_native}
      />
      <MetricCard
        label={t.transfer.metricMajor}
        done={metrics.major_prep_completed}
        total={metrics.major_prep_total}
      />
      <MetricCard
        label={t.transfer.metricCalGetc}
        done={metrics.cal_getc_completed}
        total={metrics.cal_getc_total}
      />
    </section>
  );
}

function MetricCard({
  label,
  done,
  total,
}: {
  readonly label: string;
  readonly done: number;
  readonly total: number;
}) {
  const { t } = useLanguage();
  return (
    <Card as="article" padding="compact">
      <p className="text-[13px] text-mute">{label}</p>
      <p className="mt-2 text-[32px] font-semibold tracking-tight">{`${percent(done, total)}%`}</p>
      <p className="mt-1 text-[13px] text-mute">{fill(t.transfer.unitsOf, { done, total })}</p>
    </Card>
  );
}
