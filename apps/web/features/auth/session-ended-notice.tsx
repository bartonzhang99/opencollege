"use client";

import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";

export function SessionEndedNotice() {
  const { t } = useLanguage();
  const { sessionEnded, openAuth } = useAuth();
  if (!sessionEnded) {
    return null;
  }
  return (
    <div role="alert" className="border-b border-line bg-white px-5 py-3 text-center">
      <p className="text-[14px] leading-6">{t.auth.sessionEnded}</p>
      <button
        type="button"
        onClick={() => openAuth("signin")}
        className="touch inline-flex items-center text-[14px] underline"
      >
        {t.auth.submitSignIn}
      </button>
    </div>
  );
}
