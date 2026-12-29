"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { loadProfile } from "@/lib/profile-store";

export function SaveRoadmapBanner() {
  const { t } = useLanguage();
  const { signedOut, openAuth } = useAuth();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    setVisible(signedOut && loadProfile() !== null);
  }, [signedOut]);

  if (!visible) {
    return null;
  }

  return (
    <div className="mb-6 rounded-3xl border border-line bg-white px-4 py-4 sm:px-5">
      <p className="text-[15px] leading-6">{t.account.saveBanner}</p>
      <button
        type="button"
        onClick={() => openAuth("signup")}
        className="touch mt-3 inline-flex items-center rounded-full bg-ink px-4 text-[14px] text-white"
      >
        {t.account.saveAction}
      </button>
    </div>
  );
}
