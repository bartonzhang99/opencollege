"use client";

import type { InstitutionDetailDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

export function SchoolDetail({ slug }: { readonly slug: string }) {
  const { t, locale } = useLanguage();
  const [school, setSchool] = useState<InstitutionDetailDto | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    api()
      .institution(slug)
      .then(setSchool)
      .catch(() => setMissing(true));
  }, [slug]);

  if (missing) {
    return <p className="mx-auto max-w-6xl px-5 py-16 text-mute">Campus not found.</p>;
  }
  if (!school) {
    return <p className="mx-auto max-w-6xl px-5 py-16 text-mute">…</p>;
  }

  return (
    <div className="mx-auto max-w-6xl px-5 py-16 fade-up">
      <Link href="/explore" className="text-[13px] text-mute hover:text-ink">
        {t.school.back}
      </Link>
      <h1 className="mt-4 text-[40px] font-semibold tracking-tight">
        {localize(school.name, locale)}
      </h1>
      <p className="mt-2 text-[14px] text-mute">
        {school.city}, {school.state}
      </p>
      <p className="mt-6 max-w-2xl text-[17px] leading-8 text-mute">
        {localize(school.overview, locale)}
      </p>

      <div className="mt-6 flex flex-wrap gap-2">
        {school.citations.map((citation) => (
          <CitationChip
            key={citation.sourceUrl + citation.snippet}
            citation={citation}
            verifiedLabel={t.citation.verified}
          />
        ))}
      </div>

      <section className="mt-14">
        <h2 className="text-[22px] font-semibold">{t.school.deadlines}</h2>
        <div className="mt-4 divide-y divide-line rounded-3xl border border-line bg-white">
          {school.deadlines.map((deadline) => (
            <div key={deadline.plan + deadline.date} className="flex items-center justify-between px-5 py-4">
              <span className="text-[14px]">{deadline.plan}</span>
              <span className="text-[14px] text-mute">{deadline.date}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-14">
        <h2 className="text-[22px] font-semibold">{t.school.cost}</h2>
        {school.internationalTuitionUsd ? (
          <p className="mt-3 text-[15px] text-mute">
            ${school.internationalTuitionUsd.toLocaleString()}
          </p>
        ) : null}
        <p className="mt-2 max-w-2xl text-[15px] leading-7 text-mute">
          {localize(school.aidNote, locale)}
        </p>
      </section>

      <section className="mt-14">
        <h2 className="text-[22px] font-semibold">{t.school.requirements}</h2>
        <div className="mt-4 space-y-4">
          {school.requirements.map((item) => (
            <article key={item.id} className="rounded-3xl border border-line bg-white p-5">
              <h3 className="text-[16px] font-medium">{localize(item.title, locale)}</h3>
              <p className="mt-2 text-[14px] leading-7 text-mute">{localize(item.detail, locale)}</p>
              <div className="mt-3">
                <CitationChip citation={item.citation} verifiedLabel={t.citation.verified} />
              </div>
            </article>
          ))}
        </div>
      </section>

      {school.pathways.length > 0 ? (
        <section className="mt-14">
          <h2 className="text-[22px] font-semibold">{t.school.pathways}</h2>
          <div className="mt-4 space-y-4">
            {school.pathways.map((pathway) => (
              <article key={pathway.id} className="rounded-3xl border border-line bg-white p-5">
                <p className="text-[15px] font-medium">
                  {pathway.collegeId} → {pathway.universityId} · {pathway.majorId}
                </p>
                <p className="mt-2 text-[13px] text-mute">
                  GPA {pathway.minTransferGpa.toFixed(2)} · major {pathway.competitiveMajorGpa.toFixed(2)} ·{" "}
                  {pathway.tagEligible ? t.explore.tagYes : t.explore.tagNo}
                </p>
                <ul className="mt-3 space-y-1 text-[13px] text-mute">
                  {pathway.requiredCourses.map((course) => (
                    <li key={course.code}>
                      {course.code} · {localize(course.title, locale)} · {course.units} units
                    </li>
                  ))}
                </ul>
                <div className="mt-3">
                  <CitationChip citation={pathway.citation} verifiedLabel={t.citation.verified} />
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <section className="mt-14">
        <h2 className="text-[22px] font-semibold">{t.school.visa}</h2>
        <ol className="mt-4 space-y-3">
          {school.visaChecklist.map((item, index) => (
            <li key={item.id} className="rounded-3xl border border-line bg-white p-5">
              <p className="text-[15px] font-medium">
                {index + 1}. {localize(item.title, locale)}
              </p>
              <p className="mt-2 text-[14px] leading-7 text-mute">{localize(item.detail, locale)}</p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
