"use client";

import type { AuthUser } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";

function planLabel(
  user: AuthUser,
  labels: { readonly planFree: string; readonly planPro: string; readonly planCycle: string },
): string {
  if (user.plan_tier === "pro_monthly") {
    return labels.planPro;
  }
  if (user.plan_tier === "cycle_pass") {
    return labels.planCycle;
  }
  return labels.planFree;
}

function initialFor(user: AuthUser): string {
  const source = user.display_name?.trim() || user.email;
  return source.slice(0, 1).toUpperCase();
}

export function AccountMenu() {
  const { t } = useLanguage();
  const { user, reconnecting, openAuth, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointer = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    window.addEventListener("mousedown", onPointer);
    return () => window.removeEventListener("mousedown", onPointer);
  }, [open]);

  if (reconnecting) {
    return (
      <span className="touch inline-flex items-center px-3 text-[13px] text-mute" role="status">
        {t.nav.reconnecting}
      </span>
    );
  }

  if (!user) {
    return (
      <button
        type="button"
        onClick={() => openAuth("signin")}
        className="touch inline-flex items-center rounded-full border border-line px-3 text-[13px]"
      >
        {t.nav.signIn}
      </button>
    );
  }

  const quotaText =
    user.counselor_quota_limit === null
      ? t.account.quotaUnlimited
      : t.account.quotaUsed
          .replace("{used}", String(user.counselor_queries_used))
          .replace("{limit}", String(user.counselor_quota_limit));

  return (
    <div className="relative" ref={rootRef}>
      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        className="touch inline-flex items-center gap-2 rounded-full border border-line px-2.5 text-[13px]"
        aria-expanded={open}
        aria-haspopup="menu"
      >
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-ink text-[12px] text-white">
          {initialFor(user)}
        </span>
        <span className="hidden max-w-[72px] truncate min-[420px]:inline sm:max-w-[88px]">
          {user.display_name?.trim() || user.email}
        </span>
        <span className="rounded-full bg-paper px-2 py-0.5 text-[11px] text-mute">
          {planLabel(user, t.account)}
        </span>
      </button>
      {open ? (
        <div
          role="menu"
          className="absolute right-0 z-50 mt-2 w-[min(18rem,calc(100vw-2rem))] rounded-3xl border border-line bg-white p-4 shadow-hairline"
        >
          <p className="text-[12px] text-mute">{t.account.signedInAs}</p>
          <p className="mt-1 break-all text-[15px] font-medium">
            {user.display_name?.trim() || user.email}
          </p>
          <p className="mt-3 text-[13px] text-mute">
            {planLabel(user, t.account)} · {quotaText}
          </p>
          {user.email_verified ? null : (
            <button
              type="button"
              className="touch mt-4 inline-flex w-full items-center justify-center rounded-full border border-line px-4 text-[14px]"
              onClick={() => {
                setOpen(false);
                openAuth("verify");
              }}
            >
              {t.account.confirmEmail}
            </button>
          )}
          <Link
            href="/pricing"
            className="touch mt-4 inline-flex w-full items-center justify-center rounded-full border border-line px-4 text-[14px]"
            onClick={() => setOpen(false)}
          >
            {t.account.pricing}
          </Link>
          <button
            type="button"
            className="touch mt-2 inline-flex w-full items-center justify-center rounded-full bg-ink px-4 text-[14px] text-white"
            onClick={() => {
              setOpen(false);
              void signOut();
            }}
          >
            {t.account.signOut}
          </button>
        </div>
      ) : null}
    </div>
  );
}
