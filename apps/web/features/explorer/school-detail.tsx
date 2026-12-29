"use client";

import { ApiError } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { Card, cardClass } from "@/components/ui/card";
import { LoadError } from "@/components/ui/load-error";
import { CitationChip } from "@/components/citation-chip";
import { AddToPortfolioButton } from "@/features/portfolio/add-to-portfolio-button";
import { fill } from "@/lib/fill";
import { useCatalogNames, useSchool } from "@/features/catalog/queries";
import { useLanguage } from "@/features/language/language-provider";

export function SchoolDetail({ slug }: { readonly slug: string }) {
  const { t, locale } = useLanguage();
  const { data: school, error, refetch } = useSchool(slug);
  const nameOf = useCatalogNames();

  if (error && !school) {
    const isMissing = error instanceof ApiError && error.status === 404;
    return (
      <div className="page">
        <Link href="/explore" className="touch inline-flex items-center text-[14px] text-mute hover:text-ink">
          {t.school.back}
        </Link>
        {isMissing ? (
          <p className="mt-4 text-mute">{t.school.notFound}</p>
        ) : (
          <LoadError message={t.school.error} onRetry={refetch} />
        )}
      </div>
    );
  }
  if (!school) {
    return <p className="page text-mute">…</p>;
  }

  return (
    <div className="page fade-up">
      <Link href="/explore" className="touch inline-flex items-center text-[14px] text-mute hover:text-ink">
        {t.school.back}
      </Link>
      <h1 className="page-title mt-3">{localize(school.name, locale)}</h1>
      {school.kind === "university" ? <AddToPortfolioButton schoolId={school.slug} /> : null}
      <p className="mt-2 text-[14px] text-mute">
        {school.city}, {school.state}
      </p>
      <p className="mt-5 max-w-2xl text-[16px] leading-7 text-mute md:text-[17px] md:leading-8">
        {localize(school.overview, locale)}
      </p>

      <div className="mt-5 flex flex-wrap gap-2">
        {school.citations.map((citation) => (
          <CitationChip
            key={citation.sourceUrl + citation.snippet}
            citation={citation}
            labels={t.citation}
          />
        ))}
      </div>

      <section className="mt-12">
        <h2 className="text-[22px] font-semibold">{t.school.deadlines}</h2>
        <div className={cardClass({ padding: "none", className: "mt-4 divide-y divide-line" })}>
          {school.deadlines.map((deadline) => (
            <div
              key={deadline.plan + deadline.date}
              className="flex min-h-[44px] flex-col justify-center gap-1 px-5 py-4 min-[400px]:flex-row min-[400px]:items-center min-[400px]:justify-between min-[400px]:gap-3"
            >
              <span className="break-words text-[15px]">{deadline.plan}</span>
              <span className="shrink-0 text-[15px] text-mute">{deadline.date}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-12">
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

      <section className="mt-12">
        <h2 className="text-[22px] font-semibold">{t.school.requirements}</h2>
        <div className="mt-4 space-y-3">
          {school.requirements.map((item) => (
            <Card as="article" key={item.id}>
              <h3 className="text-[16px] font-medium">{localize(item.title, locale)}</h3>
              <p className="mt-2 text-[14px] leading-7 text-mute">{localize(item.detail, locale)}</p>
              <div className="mt-3">
                <CitationChip citation={item.citation} labels={t.citation} />
              </div>
            </Card>
          ))}
        </div>
      </section>

      {school.pathways.length > 0 ? (
        <section className="mt-12">
          <h2 className="text-[22px] font-semibold">{t.school.pathways}</h2>
          <div className="mt-4 space-y-3">
            {school.pathways.map((pathway) => (
              <Card as="article" key={pathway.id}>
                <p className="break-words text-[15px] font-medium">
                  {nameOf(pathway.collegeId)} → {nameOf(pathway.universityId)} · {nameOf(pathway.majorId)}
                </p>
                <p className="mt-2 text-[13px] leading-6 text-mute">
                  {fill(t.school.minimumGpa, { gpa: pathway.minTransferGpa.toFixed(2) })}
                  {" · "}
                  {fill(t.school.majorGpa, { gpa: pathway.competitiveMajorGpa.toFixed(2) })}
                  {" · "}
                  {pathway.tagEligible ? t.explore.tagYes : t.explore.tagNo}
                </p>
                <ul className="mt-3 space-y-1 text-[13px] leading-6 text-mute">
                  {pathway.requiredCourses.map((course) => (
                    <li key={course.code} className="break-words">
                      {course.code} · {localize(course.title, locale)} · {fill(t.school.units, { count: course.units })}
                    </li>
                  ))}
                </ul>
                <div className="mt-3">
                  <CitationChip citation={pathway.citation} labels={t.citation} />
                </div>
              </Card>
            ))}
          </div>
        </section>
      ) : null}

      <section className="mt-12">
        <h2 className="text-[22px] font-semibold">{t.school.visa}</h2>
        <ol className="mt-4 space-y-3">
          {school.visaChecklist.map((item, index) => (
            <Card as="li" key={item.id}>
              <p className="text-[15px] font-medium">
                {index + 1}. {localize(item.title, locale)}
              </p>
              <p className="mt-2 text-[14px] leading-7 text-mute">{localize(item.detail, locale)}</p>
            </Card>
          ))}
        </ol>
      </section>
    </div>
  );
}
