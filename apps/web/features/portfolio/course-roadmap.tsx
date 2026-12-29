"use client";

import { ApiError, type InstitutionSummaryDto, type RoadmapDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { useEffect, useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { LoadError } from "@/components/load-error";
import { SaveRoadmapBanner } from "@/features/auth/save-roadmap-banner";
import { useAuth } from "@/features/auth/auth-provider";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { loadProfile, saveProfile, saveProfileId } from "@/lib/profile-store";

export function CourseRoadmapSection() {
  const { t, locale } = useLanguage();
  const { user, ready } = useAuth();
  const linkedProfileId = user?.profile_id;
  const [roadmap, setRoadmap] = useState<RoadmapDto | null>(null);
  const [failed, setFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [schools, setSchools] = useState<InstitutionSummaryDto[]>([]);

  useEffect(() => {
    if (!ready) {
      return;
    }
    let cancelled = false;
    const load = async () => {
      let profile = loadProfile();
      try {
        if (!profile && linkedProfileId) {
          const saved = await api().getMyProfile();
          saveProfile(saved.profile);
          saveProfileId(saved.id);
          profile = saved.profile;
        }
        if (!profile) {
          if (!cancelled) {
            setRoadmap(null);
            setFailed(false);
          }
          return;
        }
        const [nextRoadmap, explorer] = await Promise.all([api().roadmap(profile), api().explore()]);
        if (!cancelled) {
          setRoadmap(nextRoadmap);
          setSchools(explorer.institutions);
          setFailed(false);
        }
      } catch (error) {
        if (!cancelled) {
          setRoadmap(null);
          // A new account is linked to a profile before it has any answers to plan from.
          setFailed(!(error instanceof ApiError && error.status === 404));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [ready, linkedProfileId, loadAttempt]);

  if (failed) {
    return (
      <section className="mt-14">
        <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.courseRoadmap}</h2>
        <LoadError onRetry={() => setLoadAttempt((attempt) => attempt + 1)} />
      </section>
    );
  }

  if (!roadmap) {
    return null;
  }

  const nameFor = (id: string) => {
    const school = schools.find((item) => item.id === id);
    return school ? localize(school.name, locale) : id;
  };

  return (
    <section className="mt-14">
      <SaveRoadmapBanner />
      <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">{t.portfolio.courseRoadmap}</h2>
      <p className="mt-3 max-w-2xl text-[15px] leading-7 text-mute">{localize(roadmap.headline, locale)}</p>
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {roadmap.semesters.map((semester, index) => (
          <article key={semester.id} className="rounded-3xl border border-line bg-white p-5">
            <p className="text-[12px] text-mute">{String(index + 1).padStart(2, "0")}</p>
            <h3 className="mt-2 text-[18px] font-semibold tracking-tight">{localize(semester.label, locale)}</h3>
            <ul className="mt-3 space-y-2 text-[14px] leading-6 text-mute">
              {semester.items.map((item) => (
                <li key={item.en}>{localize(item, locale)}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>
      {roadmap.fits.length > 0 ? (
        <div className="mt-5 grid gap-3 md:grid-cols-3">
          {roadmap.fits.map((fit) => (
            <article key={fit.institutionId} className="rounded-3xl border border-line bg-white p-5">
              <p className="text-[12px] text-mute">
                {fit.band === "reach" ? t.roadmap.reach : fit.band === "target" ? t.roadmap.target : t.roadmap.safety}
              </p>
              <h3 className="mt-2 text-[16px] font-medium">{nameFor(fit.institutionId)}</h3>
              <p className="mt-2 text-[13px] leading-6 text-mute">{localize(fit.rationale, locale)}</p>
            </article>
          ))}
        </div>
      ) : null}
      {roadmap.findings.length > 0 ? (
        <div className="mt-5 space-y-3">
          {roadmap.findings.map((finding) => (
            <article key={finding.id} className="rounded-3xl border border-line bg-white p-5">
              <h3 className="text-[16px] font-medium">{localize(finding.title, locale)}</h3>
              <p className="mt-2 text-[14px] leading-6 text-mute">{localize(finding.detail, locale)}</p>
              <div className="mt-3">
                <CitationChip citation={finding.citation} verifiedLabel={t.citation.verified} />
              </div>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}
