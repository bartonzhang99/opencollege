"use client";

import type { InstitutionSummaryDto, RoadmapDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { SaveRoadmapBanner } from "@/features/auth/save-roadmap-banner";
import { useAuth } from "@/features/auth/auth-provider";
import { api } from "@/lib/api";
import { loadProfile, saveProfile, saveProfileId } from "@/lib/profile-store";
import { useLanguage } from "@/features/language/language-provider";

export function RoadmapView() {
  const { t, locale } = useLanguage();
  const { user } = useAuth();
  const [roadmap, setRoadmap] = useState<RoadmapDto | null>(null);
  const [schools, setSchools] = useState<InstitutionSummaryDto[]>([]);
  const [empty, setEmpty] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      let profile = loadProfile();
      if (!profile && user?.profile_id) {
        try {
          const saved = await api().getMyProfile();
          saveProfile(saved.profile);
          saveProfileId(saved.id);
          profile = saved.profile;
        } catch {
          profile = null;
        }
      }
      if (!profile) {
        if (!cancelled) {
          setEmpty(true);
        }
        return;
      }
      if (!cancelled) {
        setEmpty(false);
      }
      api()
        .explore()
        .then((result) => {
          if (!cancelled) {
            setSchools(result.institutions);
          }
        })
        .catch(() => {
          if (!cancelled) {
            setSchools([]);
          }
        });
      api()
        .roadmap(profile)
        .then((result) => {
          if (!cancelled) {
            setRoadmap(result);
          }
        })
        .catch(() => {
          if (!cancelled) {
            setEmpty(true);
          }
        });
      api()
        .saveProfile(profile)
        .then((saved) => saveProfileId(saved.id))
        .catch(() => undefined);
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [user]);

  const nameFor = (institutionId: string) => {
    const school = schools.find((item) => item.id === institutionId);
    return school ? localize(school.name, locale) : institutionId;
  };

  const campusTitle = (title: string) => {
    const match = title.match(/^([a-z0-9-]+)[:：]\s*(.*)$/);
    const id = match?.[1];
    const rest = match?.[2];
    if (!id || rest === undefined) {
      return title;
    }
    return `${nameFor(id)} · ${rest}`;
  };

  if (empty) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-16 text-center fade-up md:py-24">
        <h1 className="page-title">{t.roadmap.title}</h1>
        <p className="mt-4 text-[15px] text-mute">{t.roadmap.empty}</p>
        <Link
          href="/start"
          className="mt-8 inline-flex min-h-[44px] items-center rounded-full bg-ink px-5 text-[15px] text-white"
        >
          {t.roadmap.start}
        </Link>
      </div>
    );
  }

  if (!roadmap) {
    return <p className="page text-mute">…</p>;
  }

  return (
    <div className="page fade-up">
      <SaveRoadmapBanner />
      <h1 className="page-title">{t.roadmap.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">
        {localize(roadmap.headline, locale)}
      </p>

      <div className="mt-8 grid gap-3 md:mt-12 md:grid-cols-2 md:gap-4">
        {roadmap.semesters.map((semester, index) => (
          <article key={semester.id} className="rounded-3xl border border-line bg-white p-5 md:p-6">
            <p className="text-[12px] text-mute">{String(index + 1).padStart(2, "0")}</p>
            <h2 className="mt-2 text-[20px] font-semibold tracking-tight md:text-[22px]">
              {localize(semester.label, locale)}
            </h2>
            <ul className="mt-4 space-y-2 text-[15px] leading-7 text-mute">
              {semester.items.map((item) => (
                <li key={item.en}>{localize(item, locale)}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>

      <section className="mt-12 md:mt-16">
        <h2 className="text-[22px] font-semibold md:text-[24px]">{t.roadmap.auditor}</h2>
        <div className="mt-4 space-y-3">
          {roadmap.findings.map((finding) => (
            <article key={finding.id} className="rounded-3xl border border-line bg-white p-5">
              <div className="flex flex-col gap-2 min-[400px]:flex-row min-[400px]:items-start min-[400px]:justify-between">
                <h3 className="min-w-0 break-words text-[16px] font-medium">
                  {campusTitle(localize(finding.title, locale))}
                </h3>
                <span className="shrink-0 text-[12px] text-mute">
                  {finding.status === "met"
                    ? t.roadmap.met
                    : finding.status === "gap"
                      ? t.roadmap.gap
                      : t.roadmap.watch}
                </span>
              </div>
              <p className="mt-2 text-[14px] leading-7 text-mute">{localize(finding.detail, locale)}</p>
              <div className="mt-3">
                <CitationChip citation={finding.citation} verifiedLabel={t.citation.verified} />
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-12 md:mt-16">
        <h2 className="text-[22px] font-semibold md:text-[24px]">{t.roadmap.fit}</h2>
        <div className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {roadmap.fits.map((fit) => (
            <article key={fit.institutionId} className="rounded-3xl border border-line bg-white p-5">
              <p className="text-[12px] uppercase tracking-wide text-mute">
                {fit.band === "reach" ? t.roadmap.reach : fit.band === "target" ? t.roadmap.target : t.roadmap.safety}
              </p>
              <h3 className="mt-2 break-words text-[16px] font-medium">{nameFor(fit.institutionId)}</h3>
              <p className="mt-2 text-[13px] leading-6 text-mute">{localize(fit.rationale, locale)}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
