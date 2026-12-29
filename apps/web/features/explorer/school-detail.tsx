"use client";

import { ApiError, type InstitutionDetailDto } from "@opencollege/api-client";
import { localize, type LocalizedText } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useState } from "react";
import { LoadError } from "@/components/load-error";
import { CitationChip } from "@/components/citation-chip";
import { AddToPortfolioButton } from "@/features/portfolio/add-to-portfolio-button";
import { api } from "@/lib/api";
import { fill } from "@/lib/fill";
import { useLanguage } from "@/features/language/language-provider";

export function SchoolDetail({ slug }: { readonly slug: string }) {
  const { t, locale } = useLanguage();
  const [school, setSchool] = useState<InstitutionDetailDto | null>(null);
  const [problem, setProblem] = useState<"missing" | "failed" | null>(null);
  const [names, setNames] = useState<ReadonlyMap<string, LocalizedText>>(new Map());
  const [loadAttempt, setLoadAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setSchool(null);
    setProblem(null);
    api()
      .institution(slug)
      .then((loaded) => {
        if (!cancelled) {
          setSchool(loaded);
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setProblem(error instanceof ApiError && error.status === 404 ? "missing" : "failed");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [slug, loadAttempt]);

  useEffect(() => {
    Promise.all([api().explore(), api().majors()])
      .then(([{ institutions }, { majors }]) => {
        setNames(new Map([...institutions, ...majors].map((item) => [item.id, item.name])));
      })
      .catch(() => {
        // The pathways stay readable with ids, so missing names are not worth an error.
      });
  }, []);

  const nameOf = (id: string) => {
    const name = names.get(id);
    return name ? localize(name, locale) : id;
  };

  if (problem) {
    return (
      <div className="page">
        <Link href="/explore" className="touch inline-flex items-center text-[14px] text-mute hover:text-ink">
          {t.school.back}
        </Link>
        {problem === "missing" ? (
          <p className="mt-4 text-mute">{t.school.notFound}</p>
        ) : (
          <LoadError
            message={t.school.error}
            onRetry={() => setLoadAttempt((attempt) => attempt + 1)}
          />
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
            verifiedLabel={t.citation.verified}
          />
        ))}
      </div>

      <section className="mt-12">
        <h2 className="text-[22px] font-semibold">{t.school.deadlines}</h2>
        <div className="mt-4 divide-y divide-line rounded-3xl border border-line bg-white">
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
        <section className="mt-12">
          <h2 className="text-[22px] font-semibold">{t.school.pathways}</h2>
          <div className="mt-4 space-y-3">
            {school.pathways.map((pathway) => (
              <article key={pathway.id} className="rounded-3xl border border-line bg-white p-5">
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
                  <CitationChip citation={pathway.citation} verifiedLabel={t.citation.verified} />
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <section className="mt-12">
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
