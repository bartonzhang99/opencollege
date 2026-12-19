"use client";

import { usePathname } from "next/navigation";
import { useLanguage } from "@/features/language/language-provider";

export function SiteFooter() {
  const { t } = useLanguage();
  const pathname = usePathname();
  if (pathname === "/counselor") {
    return null;
  }
  return (
    <footer className="border-t border-line">
      <div className="mx-auto max-w-6xl px-5 py-10 text-[12px] leading-6 text-mute">
        {t.footer.note}
      </div>
    </footer>
  );
}
