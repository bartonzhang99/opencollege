"use client";

import { useEffect } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";

export default function AuthPage() {
  const { t } = useLanguage();
  const { openAuth, signedOut, user } = useAuth();

  useEffect(() => {
    if (signedOut) {
      openAuth("signin");
    }
  }, [openAuth, signedOut]);

  return (
    <div className="page fade-up">
      <h1 className="page-title">{user ? t.account.title : t.auth.signInTitle}</h1>
      <p className="mt-3 max-w-xl text-[16px] leading-7 text-mute">
        {user ? user.email : t.auth.signInSubtitle}
      </p>
      {signedOut ? (
        <button
          type="button"
          onClick={() => openAuth("signin")}
          className="touch mt-6 inline-flex items-center rounded-full bg-ink px-5 text-[15px] text-white"
        >
          {t.nav.signIn}
        </button>
      ) : null}
    </div>
  );
}
