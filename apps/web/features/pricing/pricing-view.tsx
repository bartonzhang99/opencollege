"use client";

import type { PricingResponseDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

export function PricingView() {
  const { t, locale } = useLanguage();
  const [data, setData] = useState<PricingResponseDto | null>(null);

  useEffect(() => {
    api()
      .pricing()
      .then(setData)
      .catch(() => setData(null));
  }, []);

  return (
    <div className="mx-auto max-w-6xl px-5 py-16 fade-up">
      <h1 className="text-[40px] font-semibold tracking-tight">{t.pricing.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.pricing.subtitle}</p>
      <p className="mt-3 text-[13px] text-mute">{t.pricing.agency}</p>

      <div className="mt-12 grid gap-4 md:grid-cols-3">
        {data?.plans.map((plan) => (
          <article
            key={plan.id}
            className={`rounded-3xl border bg-white p-6 ${plan.id === "cycle" ? "border-ink" : "border-line"}`}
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
            <p className="mt-4 min-h-16 text-[14px] leading-7 text-mute">
              {localize(plan.summary, locale)}
            </p>
            <Link
              href={plan.id === "free" ? "/explore" : "/start"}
              className={`mt-6 inline-flex rounded-full px-4 py-2 text-[13px] ${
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
