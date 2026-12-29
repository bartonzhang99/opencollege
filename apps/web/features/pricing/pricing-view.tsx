"use client";

import type { PricingResponseDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { LoadError } from "@/components/load-error";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

export function PricingView() {
  const { t, locale } = useLanguage();
  const [data, setData] = useState<PricingResponseDto | null>(null);

  const [failed, setFailed] = useState(false);

  const load = useCallback(() => {
    setFailed(false);
    api()
      .pricing()
      .then(setData)
      .catch(() => setFailed(true));
  }, []);

  useEffect(load, [load]);

  return (
    <div className="page fade-up">
      <h1 className="page-title">{t.pricing.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.pricing.subtitle}</p>
      <p className="mt-3 text-[13px] leading-6 text-mute">{t.pricing.agency}</p>
      {failed ? <LoadError onRetry={load} /> : null}

      <div className="mt-8 grid gap-3 md:mt-12 md:grid-cols-2 lg:grid-cols-3 md:gap-4">
        {data?.plans.map((plan) => (
          <article
            key={plan.id}
            className={`rounded-3xl border bg-white p-5 md:p-6 ${plan.id === "cycle" ? "border-ink" : "border-line"}`}
          >
            {plan.id === "cycle" ? (
              <p className="text-[11px] uppercase tracking-wide text-mute">{t.pricing.best}</p>
            ) : (
              <p className="text-[11px] uppercase tracking-wide text-mute">&nbsp;</p>
            )}
            <h2 className="mt-3 text-[22px] font-semibold tracking-tight">
              {localize(plan.name, locale)}
            </h2>
            <p className="mt-4 text-[36px] font-semibold tracking-tight">
              ${plan.priceUsd}
              <span className="ml-1 text-[14px] font-normal text-mute">
                {plan.cadence === "month"
                  ? t.pricing.perMonth
                  : plan.cadence === "year"
                    ? t.pricing.perYear
                    : t.pricing.forever}
              </span>
            </p>
            <p className="mt-4 text-[14px] leading-7 text-mute md:min-h-16">
              {localize(plan.summary, locale)}
            </p>
            <Link
              href={plan.id === "free" ? "/explore" : "/start"}
              className={`mt-6 inline-flex min-h-[44px] w-full items-center justify-center rounded-full px-4 text-[15px] ${
                plan.id === "cycle" ? "bg-ink text-white" : "border border-line"
              }`}
            >
              {plan.id === "free" ? t.pricing.ctaFree : t.pricing.ctaPaid}
            </Link>
          </article>
        ))}
      </div>
    </div>
  );
}
