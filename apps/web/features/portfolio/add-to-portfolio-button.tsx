"use client";

import { localize } from "@opencollege/shared";
import { useState } from "react";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { fill } from "@/lib/fill";

export function AddToPortfolioButton({ schoolId }: { readonly schoolId: string }) {
  const { t, locale } = useLanguage();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const add = async () => {
    setPending(true);
    setError(null);
    try {
      const profileId = loadProfileId() ?? undefined;
      const result = await api().addSchoolToPortfolio({
        school_id: schoolId,
        ...(profileId ? { profile_id: profileId } : {}),
      });
      if (result.dashboard.profile_id) {
        saveProfileId(result.dashboard.profile_id);
      }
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
      <button
        type="button"
        onClick={() => void add()}
        disabled={pending}
        className="touch inline-flex items-center justify-center rounded-full bg-ink px-4 text-[14px] text-white disabled:opacity-60"
      >
        {pending ? t.portfolio.adding : t.portfolio.addToPortfolio}
      </button>
      {message ? (
        <p className="mt-2 text-[13px] text-mute" role="status">
          {message}
        </p>
      ) : null}
      {error ? (
        <p className="mt-2 text-[13px] text-ink" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
