"use client";

import { localize } from "@opencollege/shared";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorText } from "@/components/ui/error-text";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { usePortfolioChange } from "./queries";

export function AddToPortfolioButton({ schoolId }: { readonly schoolId: string }) {
  const { t, locale } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const add = async () => {
    setPending(true);
    setError(null);
    try {
      const result = await changePortfolio((profile) =>
        api().addSchoolToPortfolio({ school_id: schoolId, ...profile }),
      );
      const name = result.notice_name ? localize(result.notice_name, locale) : "";
      setMessage(
        fill(result.notice === "already_present" ? t.portfolio.already : t.portfolio.added, { name }),
      );
    } catch {
      setError(t.portfolio.saveError);
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="mt-4">
      <Button onClick={() => void add()} disabled={pending}>
        {pending ? t.portfolio.adding : t.portfolio.addToPortfolio}
      </Button>
      {message ? (
        <p className="mt-2 text-[13px] text-mute" role="status">
          {message}
        </p>
      ) : null}
      <ErrorText className="mt-2">{error}</ErrorText>
    </div>
  );
}
