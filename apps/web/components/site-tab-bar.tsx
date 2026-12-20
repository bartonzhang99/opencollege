"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/features/language/language-provider";

const tabs = [
  { href: "/explore", key: "explore", icon: ExploreIcon },
  { href: "/roadmap", key: "roadmap", icon: RoadmapIcon },
  { href: "/transfer", key: "transfer", icon: TransferIcon },
  { href: "/counselor", key: "counselor", icon: CounselorIcon },
  { href: "/pricing", key: "pricing", icon: PricingIcon },
  { href: "/knowledge", key: "knowledge", icon: KnowledgeIcon },
] as const;

export function SiteTabBar() {
  const { t } = useLanguage();
  const pathname = usePathname();

  return (
    <nav
      className="fixed inset-x-0 bottom-0 z-40 border-t border-line/80 bg-paper/95 backdrop-blur-xl lg:hidden"
      style={{ paddingBottom: "var(--safe-bottom)" }}
      aria-label="Primary"
    >
      <div className="mx-auto grid max-w-6xl grid-cols-6">
        {tabs.map((tab) => {
          const active = pathname === tab.href || pathname.startsWith(`${tab.href}/`);
          const Icon = tab.icon;
          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={`flex min-h-[56px] flex-col items-center justify-center gap-0.5 px-1 text-center text-[11px] leading-4 ${
                active ? "text-ink" : "text-mute"
              }`}
              aria-current={active ? "page" : undefined}
            >
              <Icon active={active} />
              <span className="max-w-full truncate">{t.nav[tab.key]}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}

function ExploreIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="11" cy="11" r="6.25" stroke="currentColor" strokeWidth={active ? 1.8 : 1.5} />
      <path d="M16 16.5 20 20.5" stroke="currentColor" strokeWidth={active ? 1.8 : 1.5} strokeLinecap="round" />
    </svg>
  );
}

function RoadmapIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5 7.5h9.5a3 3 0 0 1 0 6H9.5a3 3 0 0 0 0 6H19"
        stroke="currentColor"
        strokeWidth={active ? 1.8 : 1.5}
        strokeLinecap="round"
      />
      <circle cx="5" cy="7.5" r="1.4" fill="currentColor" />
      <circle cx="19" cy="19.5" r="1.4" fill="currentColor" />
    </svg>
  );
}

function CounselorIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5.5 17.5 4 20.5l3.4-1.2A8.5 8.5 0 1 0 5.5 17.5Z"
        stroke="currentColor"
        strokeWidth={active ? 1.8 : 1.5}
        strokeLinejoin="round"
      />
    </svg>
  );
}

function PricingIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="4" y="6" width="16" height="12" rx="2.5" stroke="currentColor" strokeWidth={active ? 1.8 : 1.5} />
      <path d="M4 10h16" stroke="currentColor" strokeWidth={active ? 1.8 : 1.5} />
    </svg>
  );
}

function TransferIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5 8h10.5M12.5 5 16 8l-3.5 3"
        stroke="currentColor"
        strokeWidth={active ? 1.8 : 1.5}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M19 16H8.5M11.5 13 8 16l3.5 3"
        stroke="currentColor"
        strokeWidth={active ? 1.8 : 1.5}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function KnowledgeIcon({ active }: { readonly active: boolean }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M7 5.5h7.5A2.5 2.5 0 0 1 17 8v11.5H9.5A2.5 2.5 0 0 0 7 22V5.5Z"
        stroke="currentColor"
        strokeWidth={active ? 1.8 : 1.5}
        strokeLinejoin="round"
      />
      <path d="M7 5.5A2.5 2.5 0 0 1 9.5 3H19v16.5" stroke="currentColor" strokeWidth={active ? 1.8 : 1.5} />
    </svg>
  );
}

