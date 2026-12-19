"use client";

import { useLanguage } from "@/features/language/language-provider";

export function SiteFooter() {
  const { t } = useLanguage();
  return (
    <footer className="border-t border-line">
      <div className="mx-auto max-w-6xl px-5 py-10 text-[12px] leading-6 text-mute">
        {t.footer.note}
      </div>
    </footer>
  );
}
