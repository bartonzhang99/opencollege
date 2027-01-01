"use client";

import {
  PORTFOLIO_STEP_TITLE_MAX_LENGTH,
  type PortfolioStepDto,
  type PortfolioWorkspaceDto,
} from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { usePortfolioChange } from "./queries";
import { useSave } from "./use-save";

const STAGE_FOR_SCOPE = { shared: "materials", school: "specifics", submission: "submit" } as const;
const DEFAULT_MINUTES = 20;

export function AddStepDialog({
  open,
  portfolioId,
  schools,
  onClose,
}: {
  readonly open: boolean;
  readonly portfolioId: string;
  readonly schools: PortfolioWorkspaceDto["portfolio"]["schools"];
  readonly onClose: () => void;
}) {
  const { t, locale } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, setError, save } = useSave();
  const [title, setTitle] = useState("");
  const [scope, setScope] = useState<PortfolioStepDto["scope"]>("shared");
  const [schoolId, setSchoolId] = useState("");

  const close = () => {
    setError(null);
    onClose();
  };

  const add = async () => {
    if (!title.trim()) {
      return;
    }
    const saved = await save(() =>
      changePortfolio((profile) =>
        api().createPortfolioStep(portfolioId, {
          ...profile,
          title: title.trim(),
          scope,
          stage: STAGE_FOR_SCOPE[scope],
          minutes: DEFAULT_MINUTES,
          ...(scope === "school" && schoolId ? { school_id: schoolId } : {}),
        }),
      ),
    );
    if (saved) {
      setTitle("");
      close();
    }
  };

  return (
    <Dialog open={open} title={t.portfolio.addStep} onClose={close} error={error}>
      <Field label={t.portfolio.stepTitle}>
        {(control) => (
          <input
            {...control}
            value={title}
            maxLength={PORTFOLIO_STEP_TITLE_MAX_LENGTH}
            onChange={(event) => setTitle(event.target.value)}
          />
        )}
      </Field>
      <Field label={t.portfolio.filters.all} className="mt-3">
        {(control) => (
          <select
            {...control}
            value={scope}
            onChange={(event) => setScope(event.target.value as typeof scope)}
          >
            <option value="shared">{t.portfolio.scopeShared}</option>
            <option value="school">{t.portfolio.scopeSchool}</option>
            <option value="submission">{t.portfolio.scopeSubmission}</option>
          </select>
        )}
      </Field>
      {scope === "school" ? (
        <Field label={t.portfolio.schoolPicker} className="mt-3">
          {(control) => (
            <select {...control} value={schoolId} onChange={(event) => setSchoolId(event.target.value)}>
              <option value="">{t.portfolio.schoolPicker}</option>
              {schools.map((school) => (
                <option key={school.id} value={school.id}>
                  {localize(school.name, locale)}
                </option>
              ))}
            </select>
          )}
        </Field>
      ) : null}
      <Button size="lg" disabled={pending} onClick={() => void add()} className="mt-4 w-full">
        {t.portfolio.add}
      </Button>
    </Dialog>
  );
}
