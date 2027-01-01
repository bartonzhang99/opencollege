"use client";

import type { PortfolioWorkspaceDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { LoadError } from "@/components/ui/load-error";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { usePortfolioChange, usePortfolios } from "./queries";
import { useSave } from "./use-save";

export function AddSchoolDialog({
  portfolio,
  onClose,
}: {
  readonly portfolio: PortfolioWorkspaceDto["portfolio"];
  readonly onClose: () => void;
}) {
  const { t } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, save } = useSave();
  const [schoolId, setSchoolId] = useState("");

  const add = async () => {
    const saved = await save(() =>
      changePortfolio((profile) =>
        api().addPortfolioSchool(portfolio.id, { ...profile, school_id: schoolId }),
      ),
    );
    if (saved) {
      onClose();
    }
  };

  return (
    <Dialog open title={t.portfolio.addSchool} onClose={onClose} error={error}>
      <SchoolPicker
        pathway={portfolio.pathway}
        value={schoolId}
        onChange={setSchoolId}
        taken={portfolio.schools.map((school) => school.id)}
      />
      <Button size="lg" disabled={pending || !schoolId} onClick={() => void add()} className="mt-4 w-full">
        {t.portfolio.add}
      </Button>
    </Dialog>
  );
}

function SchoolPicker({
  pathway,
  value,
  onChange,
  taken,
}: {
  readonly pathway: PortfolioWorkspaceDto["portfolio"]["pathway"];
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly taken: readonly string[];
}) {
  const { locale, t } = useLanguage();
  const { data: dashboard, isError, refetch } = usePortfolios();
  const schools = (dashboard?.options.schools ?? []).filter(
    (school) => school.pathways.includes(pathway) && !taken.includes(school.id),
  );

  if (isError) {
    return <LoadError onRetry={refetch} />;
  }

  return (
    <Field label={t.portfolio.schoolPicker}>
      {(control) => (
        <select {...control} value={value} onChange={(event) => onChange(event.target.value)}>
          <option value="">{t.portfolio.schoolPicker}</option>
          {schools.map((school) => (
            <option key={school.id} value={school.id}>
              {localize(school.name, locale)}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}
