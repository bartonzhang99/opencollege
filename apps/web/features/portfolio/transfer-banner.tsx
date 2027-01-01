"use client";

import type { PortfolioDashboardDto } from "@opencollege/api-client";
import Link from "next/link";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/features/language/language-provider";

export function TransferBanner({
  transfer,
}: {
  readonly transfer: NonNullable<PortfolioDashboardDto["transfer"]>;
}) {
  const { t } = useLanguage();
  return (
    <Card padding="compact" className="mt-4">
      <p className="text-[14px] leading-6">{t.portfolio.transferBanner}</p>
      {transfer.present && transfer.transferable_units_completed !== null ? (
        <p className="mt-2 text-[13px] text-mute">
          {transfer.transferable_units_completed} / {transfer.transferable_units_target ?? 60}
        </p>
      ) : null}
      <Link href="/transfer" className="touch mt-3 inline-flex items-center text-[14px] underline">
        {t.portfolio.transferLink}
      </Link>
    </Card>
  );
}
