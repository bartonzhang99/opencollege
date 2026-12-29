"use client";

import { localize } from "@opencollege/shared";
import { CitationChip } from "@/components/citation-chip";
import { Card } from "@/components/ui/card";
import { LoadError } from "@/components/ui/load-error";
import { SaveRoadmapBanner } from "@/features/auth/save-roadmap-banner";
import { useCatalogNames } from "@/features/catalog/queries";
import { useLanguage } from "@/features/language/language-provider";
import { useRoadmap } from "./queries";

export function CourseRoadmapSection() {
  const { t, locale } = useLanguage();
  const { data: roadmap, isError, refetch } = useRoadmap();
  const nameOf = useCatalogNames();

  if (isError) {
    return (
      <section className="mt-14">
        <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.courseRoadmap}</h2>
        <LoadError onRetry={refetch} />
      </section>
    );
  }

  if (!roadmap) {
    return null;
  }

  return (
    <section className="mt-14">
      <SaveRoadmapBanner />
      <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.courseRoadmap}</h2>
      <p className="mt-3 max-w-2xl text-[15px] leading-7 text-mute">{localize(roadmap.headline, locale)}</p>
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {roadmap.semesters.map((semester, index) => (
          <Card as="article" key={semester.id}>
            <p className="text-[12px] text-mute">{String(index + 1).padStart(2, "0")}</p>
            <h3 className="mt-2 text-[18px] font-semibold tracking-tight">{localize(semester.label, locale)}</h3>
            <ul className="mt-3 space-y-2 text-[14px] leading-6 text-mute">
              {semester.items.map((item) => (
                <li key={item.en}>{localize(item, locale)}</li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
      {roadmap.fits.length > 0 ? (
        <div className="mt-5 grid gap-3 md:grid-cols-3">
          {roadmap.fits.map((fit) => (
            <Card as="article" key={fit.institutionId}>
              <p className="text-[12px] text-mute">
                {fit.band === "reach" ? t.roadmap.reach : fit.band === "target" ? t.roadmap.target : t.roadmap.safety}
              </p>
              <h3 className="mt-2 text-[16px] font-medium">{nameOf(fit.institutionId)}</h3>
              <p className="mt-2 text-[13px] leading-6 text-mute">{localize(fit.rationale, locale)}</p>
            </Card>
          ))}
        </div>
      ) : null}
      {roadmap.findings.length > 0 ? (
        <div className="mt-5 space-y-3">
          {roadmap.findings.map((finding) => (
            <Card as="article" key={finding.id}>
              <h3 className="text-[16px] font-medium">{localize(finding.title, locale)}</h3>
              <p className="mt-2 text-[14px] leading-6 text-mute">{localize(finding.detail, locale)}</p>
              <div className="mt-3">
                <CitationChip citation={finding.citation} labels={t.citation} />
              </div>
            </Card>
          ))}
        </div>
      ) : null}
    </section>
  );
}
