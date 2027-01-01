"use client";

import { PORTFOLIO_NAME_MAX_LENGTH } from "@opencollege/api-client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { usePortfolioChange } from "./queries";
import { useSave } from "./use-save";

export function RenameDialog({
  portfolioId,
  currentName,
  onClose,
}: {
  readonly portfolioId: string;
  readonly currentName: string;
  readonly onClose: () => void;
}) {
  const { t } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, save } = useSave();
  const [name, setName] = useState(currentName);

  const rename = async () => {
    const next = name.trim();
    if (!next) {
      return;
    }
    const saved = await save(() =>
      changePortfolio((profile) => api().renamePortfolio(portfolioId, { ...profile, name: next })),
    );
    if (saved) {
      onClose();
    }
  };

  return (
    <Dialog open title={t.portfolio.editName} onClose={onClose} error={error}>
      <Field label={t.portfolio.name}>
        {(control) => (
          <input
            {...control}
            value={name}
            maxLength={PORTFOLIO_NAME_MAX_LENGTH}
            onChange={(event) => setName(event.target.value)}
          />
        )}
      </Field>
      <Button size="lg" disabled={pending} onClick={() => void rename()} className="mt-4 w-full">
        {t.portfolio.save}
      </Button>
    </Dialog>
  );
}
