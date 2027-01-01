"use client";

import type { PortfolioDashboardDto } from "@opencollege/api-client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { PortfolioFormFields, type PortfolioForm } from "./portfolio-form-fields";
import { usePortfolioChange } from "./queries";
import { useSave } from "./use-save";

const EMPTY_FORM: PortfolioForm = {
  name: "",
  pathway: "ca_cc_transfer",
  term: "",
  major: "computer-science",
  college: "de-anza",
  schools: [],
};

/** Stays mounted while closed, so that closing it by accident keeps the answers. */
export function CreatePortfolioDialog({
  open,
  options,
  onClose,
}: {
  readonly open: boolean;
  readonly options: PortfolioDashboardDto["options"];
  readonly onClose: () => void;
}) {
  const { t } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, setError, save } = useSave();
  const [form, setForm] = useState(EMPTY_FORM);

  const close = () => {
    setError(null);
    onClose();
  };

  const create = async () => {
    const name = form.name.trim();
    if (!name) {
      setError(t.portfolio.nameRequired);
      return;
    }
    if (form.schools.length === 0) {
      setError(t.portfolio.schoolHint);
      return;
    }
    const saved = await save(() =>
      changePortfolio((profile) =>
        api().createPortfolio({
          ...profile,
          name,
          pathway: form.pathway,
          entry_term: form.term || (options.entry_terms[0] ?? ""),
          major_slug: form.major,
          school_ids: [...form.schools],
          ...(form.pathway === "ca_cc_transfer" ? { cc_id: form.college } : {}),
        }),
      ),
    );
    if (saved) {
      setForm((current) => ({ ...current, name: "", schools: [] }));
      close();
    }
  };

  return (
    <Dialog open={open} title={t.portfolio.createTitle} onClose={close} error={error}>
      <p className="text-[14px] leading-6 text-mute">{t.portfolio.createSubtitle}</p>
      <PortfolioFormFields
        form={form}
        options={options}
        update={(change) => setForm((current) => ({ ...current, ...change }))}
      />
      <Button size="lg" disabled={pending} onClick={() => void create()} className="mt-4 w-full">
        {t.portfolio.generate}
      </Button>
    </Dialog>
  );
}
