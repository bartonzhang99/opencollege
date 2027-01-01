"use client";

import { SignInPrompt } from "@/features/auth/sign-in-prompt";
import { useLanguage } from "@/features/language/language-provider";

export function SaveRoadmapBanner() {
  const { t } = useLanguage();
  return (
    <SignInPrompt message={t.account.saveBanner} action={t.account.saveAction} className="mb-6" />
  );
}
