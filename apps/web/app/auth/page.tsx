"use client";

import { useEffect } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";

export default function AuthPage() {
  const { t } = useLanguage();
  const { openAuth, user } = useAuth();

  useEffect(() => {
    if (!user) {
      openAuth("signin");
    }
  }, [openAuth, user]);

  return (
    <div className="page fade-up">
      <h1 className="page-title">{user ? t.account.title : t.auth.signInTitle}</h1>
      <p className="mt-3 max-w-xl text-[16px] leading-7 text-mute">
        {user ? user.email : t.auth.signInSubtitle}
      </p>
    </div>
  );
}
