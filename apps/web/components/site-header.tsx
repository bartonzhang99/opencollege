"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/features/language/language-provider";

const links = [
  { href: "/explore", key: "explore" },
  { href: "/roadmap", key: "roadmap" },
  { href: "/counselor", key: "counselor" },
  { href: "/pricing", key: "pricing" },
  { href: "/knowledge", key: "knowledge" },
] as const;

export function SiteHeader() {
  const { t, locale, setLocale } = useLanguage();
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-line/80 bg-paper/80 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-5">
        <Link href="/" className="shrink-0 text-[15px] font-semibold tracking-tight">
          {t.brand}
        </Link>
        <nav className="hidden items-center gap-6 text-[13px] text-mute md:flex">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={pathname === link.href ? "text-ink" : "hover:text-ink"}
            >
              {t.nav[link.key]}
            </Link>
          ))}
        </nav>
        <div className="flex shrink-0 items-center gap-3">
          <div className="flex rounded-full border border-line p-0.5 text-[11px]">
            <button
              type="button"
              onClick={() => setLocale("en")}
              className={`rounded-full px-2.5 py-1 ${locale === "en" ? "bg-ink text-white" : "text-mute"}`}
            >
              {t.language.en}
            </button>
            <button
              type="button"
              onClick={() => setLocale("zh-Hans")}
              className={`whitespace-nowrap rounded-full px-2.5 py-1 ${locale === "zh-Hans" ? "bg-ink text-white" : "text-mute"}`}
            >
              {t.language.zh}
            </button>
          </div>
          <Link
            href="/start"
            className="rounded-full bg-ink px-3.5 py-1.5 text-[12px] text-white"
          >
            {t.nav.start}
          </Link>
        </div>
      </div>
      <nav className="flex gap-4 overflow-x-auto border-t border-line/70 px-5 py-2 text-[12px] text-mute md:hidden">
        {links.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={`shrink-0 ${pathname === link.href ? "text-ink" : ""}`}
          >
            {t.nav[link.key]}
          </Link>
        ))}
      </nav>
    </header>
  );
}
