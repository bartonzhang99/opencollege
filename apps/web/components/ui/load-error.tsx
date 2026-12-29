"use client";

import { Button } from "@/components/ui/button";
import { useLanguage } from "@/features/language/language-provider";

export function LoadError({
  message,
  onRetry,
}: {
  readonly message?: string;
  readonly onRetry: () => unknown;
}) {
  const { t } = useLanguage();
  return (
    <div className="mt-6" role="alert">
      <p className="text-[15px] leading-7">{message ?? t.common.loadError}</p>
      <Button variant="outline" onClick={() => void onRetry()} className="mt-3">
        {t.common.retry}
      </Button>
    </div>
  );
}
