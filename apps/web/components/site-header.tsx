"use client";

import Link from "next/link";
import { AccountMenu } from "@/features/auth/account-menu";
import { useLanguage } from "@/features/language/language-provider";

export function SiteHeader() {
  const { t, locale, setLocale } = useLanguage();

  return (
    <header
      className="sticky top-0 z-40 border-b border-line/80 bg-paper/90 backdrop-blur-xl"
      style={{ paddingTop: "var(--safe-top)" }}
    >
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 px-4 sm:gap-3 sm:px-5">
        <Link href="/" className="touch inline-flex min-w-0 shrink items-center text-[15px] font-semibold tracking-tight">
          {t.brand}
        </Link>
        <nav className="hidden items-center gap-6 text-[13px] text-mute lg:flex">
          <Link href="/plan" className="hover:text-ink">
            {t.nav.plan}
          </Link>
          <Link href="/explore" className="hover:text-ink">
            {t.nav.explore}
          </Link>
          <Link href="/roadmap" className="hover:text-ink">
            {t.nav.roadmap}
          </Link>
          <Link href="/transfer" className="hover:text-ink">
            {t.nav.transfer}
          </Link>
          <Link href="/counselor" className="hover:text-ink">
            {t.nav.counselor}
          </Link>
          <Link href="/pricing" className="hover:text-ink">
            {t.nav.pricing}
          </Link>
          <Link href="/knowledge" className="hover:text-ink">
            {t.nav.knowledge}
          </Link>
        </nav>
        <div className="flex min-w-0 shrink-0 items-center gap-1.5 sm:gap-2">
          <div className="flex rounded-full border border-line p-0.5 text-[12px]">
            <button
              type="button"
              onClick={() => setLocale("en")}
              className={`touch rounded-full px-2.5 sm:px-3 ${locale === "en" ? "bg-ink text-white" : "text-mute"}`}
              aria-pressed={locale === "en"}
            >
              {t.language.en}
            </button>
            <button
              type="button"
              onClick={() => setLocale("zh-Hans")}
              className={`touch whitespace-nowrap rounded-full px-2.5 sm:px-3 ${locale === "zh-Hans" ? "bg-ink text-white" : "text-mute"}`}
              aria-pressed={locale === "zh-Hans"}
            >
              {t.language.zh}
            </button>
          </div>
          <AccountMenu />
          <Link
            href="/plan"
            className="touch hidden items-center rounded-full bg-ink px-3 text-[13px] text-white min-[400px]:inline-flex sm:px-3.5"
          >
            {t.nav.plan}
          </Link>
        </div>
      </div>
    </header>
  );
}
