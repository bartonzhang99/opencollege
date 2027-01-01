"use client";

import { localize } from "@opencollege/shared";
import Link from "next/link";
import { buttonClass } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { LoadError } from "@/components/ui/load-error";
import { usePricing } from "@/features/catalog/queries";
import { useLanguage } from "@/features/language/language-provider";

export function PricingView() {
  const { t, locale } = useLanguage();
  const { data, isError, refetch } = usePricing();

  return (
    <div className="page fade-up">
      <h1 className="page-title">{t.pricing.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.pricing.subtitle}</p>
      <p className="mt-3 text-[13px] leading-6 text-mute">{t.pricing.agency}</p>
      {isError ? <LoadError onRetry={refetch} /> : null}

      <div className="mt-8 grid gap-3 md:mt-12 md:grid-cols-2 lg:grid-cols-3 md:gap-4">
        {data?.plans.map((plan) => (
          <Card as="article" key={plan.id} padding="large" highlighted={plan.id === "cycle"}>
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
              className={buttonClass({
                variant: plan.id === "cycle" ? "primary" : "secondary",
                size: "lg",
                className: "mt-6 w-full",
              })}
            >
              {plan.id === "free" ? t.pricing.ctaFree : t.pricing.ctaPaid}
            </Link>
          </Card>
        ))}
      </div>
    </div>
  );
}
