"use client";

import { useEffect } from "react";

const VISIBLE_MS = 4200;

/** A short message that closes itself. */
export function Toast({
  message,
  onDone,
}: {
  readonly message: string | null;
  /** Keep this stable between renders, or the timer restarts. */
  readonly onDone: () => void;
}) {
  useEffect(() => {
    if (!message) {
      return;
    }
    const timer = window.setTimeout(onDone, VISIBLE_MS);
    return () => window.clearTimeout(timer);
  }, [message, onDone]);

  return message ? (
    <p
      role="status"
      className="fixed inset-x-4 bottom-[calc(var(--tabbar-h)+var(--safe-bottom)+12px)] z-30 mx-auto max-w-lg rounded-2xl bg-ink px-4 py-3 text-center text-[14px] text-white lg:bottom-6"
    >
      {message}
    </p>
  ) : null;
}
