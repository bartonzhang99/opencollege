"use client";

import { useLanguage } from "@/features/language/language-provider";

export function LoadError({
  message,
  onRetry,
}: {
  readonly message?: string;
  readonly onRetry: () => void;
}) {
  const { t } = useLanguage();
  return (
    <div className="mt-6" role="alert">
      <p className="text-[15px] leading-7">{message ?? t.common.loadError}</p>
      <button
        type="button"
        onClick={onRetry}
        className="touch mt-3 inline-flex items-center rounded-full border border-ink px-4 text-[14px]"
      >
        {t.common.retry}
      </button>
    </div>
  );
}
