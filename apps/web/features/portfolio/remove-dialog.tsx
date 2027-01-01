"use client";

import { useRouter } from "next/navigation";
import { ConfirmDialog } from "@/components/ui/dialog";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { usePortfolioChange } from "./queries";
import { useSave } from "./use-save";

export type Removal =
  | { readonly kind: "portfolio" }
  | { readonly kind: "school" | "step"; readonly id: string; readonly name: string };

/** Asks before deleting a portfolio, or a school or step in it. */
export function RemoveDialog({
  portfolioId,
  target,
  onClose,
}: {
  readonly portfolioId: string;
  readonly target: Removal;
  readonly onClose: () => void;
}) {
  const { t } = useLanguage();
  const router = useRouter();
  const changePortfolio = usePortfolioChange();
  const { pending, error, save } = useSave();

  const remove = async () => {
    const saved = await save(() =>
      changePortfolio(({ profile_id: profileId }) => {
        if (target.kind === "portfolio") {
          return api().deletePortfolio(portfolioId, profileId);
        }
        return target.kind === "school"
          ? api().removePortfolioSchool(portfolioId, target.id, profileId)
          : api().deletePortfolioStep(portfolioId, target.id, profileId);
      }),
    );
    if (saved && target.kind === "portfolio") {
      router.push("/plan");
    } else if (saved) {
      onClose();
    }
  };

  const texts = {
    portfolio: { label: t.portfolio.deletePortfolio, message: t.portfolio.confirmDelete },
    school: { label: t.portfolio.removeSchool, message: t.portfolio.confirmRemoveSchool },
    step: { label: t.portfolio.deleteStep, message: t.portfolio.confirmDeleteStep },
  };
  const { label, message } = texts[target.kind];
  return (
    <ConfirmDialog
      title={label}
      message={target.kind === "portfolio" ? message : fill(message, { name: target.name })}
      confirmLabel={label}
      pending={pending}
      error={error}
      onConfirm={() => void remove()}
      onClose={onClose}
    />
  );
}
