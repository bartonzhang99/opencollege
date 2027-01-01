"use client";

import {
  PORTFOLIO_NAME_MAX_LENGTH,
  PORTFOLIO_SCHOOLS_MAX,
  type ApplicationPlanPathway,
  type PortfolioDashboardDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { Field } from "@/components/ui/field";
import { useLanguage } from "@/features/language/language-provider";

export type PortfolioForm = {
  readonly name: string;
  readonly pathway: ApplicationPlanPathway;
  /** Empty until the student picks one. The first term on offer is used until then. */
  readonly term: string;
  readonly major: string;
  readonly college: string;
  readonly schools: readonly string[];
};

type FieldsProps = {
  readonly form: PortfolioForm;
  readonly options: PortfolioDashboardDto["options"];
  readonly update: (change: Partial<PortfolioForm>) => void;
};

export function PortfolioFormFields({ form, options, update }: FieldsProps) {
  const { t, locale } = useLanguage();
  return (
    <>
      <Field label={t.portfolio.name} className="mt-4">
        {(control) => (
          <input
            {...control}
            value={form.name}
            maxLength={PORTFOLIO_NAME_MAX_LENGTH}
            onChange={(event) => update({ name: event.target.value })}
          />
        )}
      </Field>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <Field label={t.portfolio.pathway}>
          {(control) => (
            <select
              {...control}
              value={form.pathway}
              onChange={(event) =>
                // The pathways offer different schools, so a hidden choice must not be saved.
                update({ pathway: event.target.value as ApplicationPlanPathway, schools: [] })
              }
            >
              <option value="ca_cc_transfer">{t.portfolio.caCcTransfer}</option>
              <option value="direct_undergrad">{t.portfolio.directUndergrad}</option>
            </select>
          )}
        </Field>
        <Field label={t.portfolio.term}>
          {(control) => (
            <select
              {...control}
              value={form.term || options.entry_terms[0]}
              onChange={(event) => update({ term: event.target.value })}
            >
              {options.entry_terms.map((term) => (
                <option key={term} value={term}>
                  {term}
                </option>
              ))}
            </select>
          )}
        </Field>
      </div>
      <Field label={t.portfolio.major} className="mt-3">
        {(control) => (
          <select
            {...control}
            value={form.major}
            onChange={(event) => update({ major: event.target.value })}
          >
            {options.majors.map((major) => (
              <option key={major.slug} value={major.slug}>
                {localize(major.name, locale)}
              </option>
            ))}
          </select>
        )}
      </Field>
      {form.pathway === "ca_cc_transfer" ? (
        <Field label={t.portfolio.college} className="mt-3">
          {(control) => (
            <select
              {...control}
              value={form.college}
              onChange={(event) => update({ college: event.target.value })}
            >
              {options.community_colleges.map((college) => (
                <option key={college.id} value={college.id}>
                  {localize(college.name, locale)}
                </option>
              ))}
            </select>
          )}
        </Field>
      ) : null}
      <SchoolChoices form={form} options={options} update={update} />
    </>
  );
}

function SchoolChoices({ form, options, update }: FieldsProps) {
  const { t, locale } = useLanguage();
  const choices = options.schools.filter((school) => school.pathways.includes(form.pathway));
  const toggle = (id: string) =>
    update({
      schools: form.schools.includes(id)
        ? form.schools.filter((school) => school !== id)
        : [...form.schools, id].slice(0, PORTFOLIO_SCHOOLS_MAX),
    });
  return (
    <fieldset className="mt-4">
      <legend className="text-[13px] text-mute">{t.portfolio.schoolPicker}</legend>
      <p className="mt-1 text-[12px] text-mute">{t.portfolio.schoolHint}</p>
      <div className="mt-2 grid gap-2">
        {choices.map((school) => (
          <label
            key={school.id}
            className="flex min-h-[44px] items-center gap-3 rounded-2xl border border-line px-3"
          >
            <input
              type="checkbox"
              checked={form.schools.includes(school.id)}
              onChange={() => toggle(school.id)}
            />
            <span className="text-[14px]">{localize(school.name, locale)}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
