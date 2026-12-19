"use client";

import Link from "next/link";
import { useLanguage } from "@/features/language/language-provider";

export default function HomePage() {
  const { t } = useLanguage();
  return (
    <div className="fade-up">
      <section className="mx-auto max-w-6xl px-5 pb-24 pt-24 md:pt-32">
        <p className="text-[13px] tracking-wide text-mute">{t.landing.eyebrow}</p>
        <h1 className="mt-5 max-w-3xl text-[44px] font-semibold leading-[1.05] tracking-tight md:text-[72px]">
          {t.landing.headline}
        </h1>
        <p className="mt-6 max-w-xl text-[18px] leading-8 text-mute">{t.landing.subhead}</p>
        <div className="mt-10 flex flex-wrap gap-3">
          <Link href="/start" className="rounded-full bg-ink px-5 py-2.5 text-[14px] text-white">
            {t.landing.primaryCta}
          </Link>
          <Link href="/explore" className="rounded-full border border-line px-5 py-2.5 text-[14px]">
            {t.landing.secondaryCta}
          </Link>
        </div>
        <p className="mt-8 text-[13px] text-mute">{t.landing.priceNote}</p>
      </section>

      <section className="border-y border-line bg-white">
        <div className="mx-auto grid max-w-6xl gap-px bg-line md:grid-cols-2">
          <article className="bg-white px-8 py-14">
            <h2 className="text-[28px] font-semibold tracking-tight">{t.landing.trackUndergradTitle}</h2>
            <p className="mt-4 max-w-md text-[15px] leading-7 text-mute">{t.landing.trackUndergradBody}</p>
          </article>
          <article className="bg-white px-8 py-14">
            <h2 className="text-[28px] font-semibold tracking-tight">{t.landing.trackTransferTitle}</h2>
            <p className="mt-4 max-w-md text-[15px] leading-7 text-mute">{t.landing.trackTransferBody}</p>
          </article>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-24">
        <h2 className="text-[32px] font-semibold tracking-tight">{t.landing.proofTitle}</h2>
        <p className="mt-4 max-w-2xl text-[16px] leading-8 text-mute">{t.landing.proofBody}</p>
      </section>
    </div>
  );
}
