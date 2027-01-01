"use client";

import type { TransferTrackerOptionsDto, TransferTrackerPlanDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Field } from "@/components/ui/field";
import { ToggleButton } from "@/components/ui/toggle-button";
import { useLanguage } from "@/features/language/language-provider";
import { NumberField } from "./number-field";

const GPA_MAX = 4;
const UNITS_MAX = 200;

/** The college, major, grades, units and target campuses that the plan is built from. */
export function PlanFields({
  options,
  plan,
  onSelect,
  onToggleTarget,
  onProgress,
}: {
  readonly options: TransferTrackerOptionsDto;
  readonly plan: TransferTrackerPlanDto;
  readonly onSelect: (change: { readonly ccId?: string; readonly major?: string }) => void;
  readonly onToggleTarget: (campusId: string) => void;
  readonly onProgress: (
    change: Partial<Pick<TransferTrackerPlanDto, "current_gpa" | "completed_transferable_units">>,
  ) => void;
}) {
  const { t, locale } = useLanguage();
  const college = options.community_colleges.find((item) => item.id === plan.cc_id);
  const isQuarter = plan.unit_system === "quarter";
  return (
    <>
      <section className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Field label={t.transfer.college} className="min-w-0">
          {(control) => (
            <select
              {...control}
              value={plan.cc_id}
              onChange={(event) => onSelect({ ccId: event.target.value })}
            >
              {options.community_colleges.map((item) => (
                <option key={item.id} value={item.id}>
                  {localize(item.name, locale)}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label={t.transfer.major} className="min-w-0">
          {(control) => (
            <select
              {...control}
              value={plan.major_slug}
              onChange={(event) => onSelect({ major: event.target.value })}
            >
              {options.majors.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {localize(item.name, locale)}
                </option>
              ))}
            </select>
          )}
        </Field>
        <NumberField
          label={t.transfer.gpa}
          value={plan.current_gpa}
          max={GPA_MAX}
          step={0.01}
          className="min-w-0"
          onChange={(value) => onProgress({ current_gpa: value })}
        />
        <NumberField
          label={`${t.transfer.units} · ${isQuarter ? t.transfer.unitsQuarter : t.transfer.unitsSemester}`}
          value={plan.completed_transferable_units}
          max={UNITS_MAX}
          step={0.5}
          className="min-w-0 sm:col-span-2 lg:col-span-2"
          onChange={(value) => onProgress({ completed_transferable_units: value })}
        />
      </section>
      <p className="mt-3 text-[13px] leading-6 text-mute">
        {isQuarter ? t.transfer.quarterNote : t.transfer.semesterNote}
        {college ? ` · ${college.city}` : ""}
      </p>
      <fieldset className="mt-5 min-w-0">
        <legend className="mb-2 text-[13px] text-mute">{t.transfer.targets}</legend>
        <div className="flex flex-wrap gap-2">
          {options.campuses.map((campus) => (
            <ToggleButton
              key={campus.id}
              size="sm"
              pressed={plan.target_school_ids.includes(campus.id)}
              onClick={() => onToggleTarget(campus.id)}
            >
              {localize(campus.name, locale)}
            </ToggleButton>
          ))}
        </div>
      </fieldset>
    </>
  );
}
