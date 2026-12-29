"use client";

import type { ExplorerResponseDto, TransferPathwayDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { LoadError } from "@/components/load-error";
import { AddToPortfolioButton } from "@/features/portfolio/add-to-portfolio-button";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

type TrackFilter = "all" | "undergrad" | "cc_transfer";

export function ExplorerView() {
  const { t, locale } = useLanguage();
  const [track, setTrack] = useState<TrackFilter>("all");
  const [query, setQuery] = useState("");
  const [major, setMajor] = useState("");
  const [tagOnly, setTagOnly] = useState(false);
  const [data, setData] = useState<ExplorerResponseDto | null>(null);
  const [failed, setFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api()
      .explore({
        ...(track === "all" ? {} : { track }),
        ...(query ? { q: query } : {}),
        ...(major ? { major } : {}),
        ...(tagOnly ? { tagOnly: true } : {}),
      })
      .then((result) => {
        if (!cancelled) {
          setData(result);
          setFailed(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setFailed(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [track, query, major, tagOnly, loadAttempt]);

  const pathwaysBySchool = useMemo(() => {
    const map = new Map<string, TransferPathwayDto[]>();
    for (const pathway of data?.pathways ?? []) {
      const list = map.get(pathway.universityId) ?? [];
      list.push(pathway);
      map.set(pathway.universityId, list);
    }
    return map;
  }, [data]);

  return (
    <div className="page fade-up">
      <h1 className="page-title">{t.explore.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.explore.subtitle}</p>

      <div className="mt-8 grid gap-3">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={t.explore.search}
          className="field"
        />
        <div className="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2">
          <select
            aria-label={t.explore.trackLabel}
            value={track}
            onChange={(event) => setTrack(event.target.value as TrackFilter)}
            className="field"
          >
            <option value="all">{t.explore.trackAll}</option>
            <option value="undergrad">{t.explore.trackUndergrad}</option>
            <option value="cc_transfer">{t.explore.trackTransfer}</option>
          </select>
          <select
            aria-label={t.explore.majorLabel}
            value={major}
            onChange={(event) => setMajor(event.target.value)}
            className="field"
          >
            <option value="">{t.explore.majorAll}</option>
            <option value="computer-science">{t.majors["computer-science"]}</option>
            <option value="economics">{t.majors.economics}</option>
            <option value="data-science">{t.majors["data-science"]}</option>
          </select>
        </div>
        <button
          type="button"
          onClick={() => setTagOnly((current) => !current)}
          className={`touch inline-flex items-center justify-center rounded-full border px-4 text-[15px] ${
            tagOnly ? "border-ink bg-ink text-white" : "border-line bg-white text-ink"
          }`}
        >
          {t.explore.tagOnly}
        </button>
      </div>

      {failed ? (
        <LoadError
          message={t.explore.error}
          onRetry={() => setLoadAttempt((attempt) => attempt + 1)}
        />
      ) : null}
      {data && data.institutions.length === 0 ? (
        <p className="mt-12 text-[15px] text-mute">{t.explore.empty}</p>
      ) : null}

      <div className="mt-8 grid gap-3 md:grid-cols-2 md:gap-4">
        {data?.institutions.map((school) => (
          <article
            key={school.id}
            className="rounded-3xl border border-line bg-white p-5 transition hover:border-ink md:p-6"
          >
            <Link href={`/explore/${school.slug}`} className="block">
              <div className="flex flex-col gap-3 min-[400px]:flex-row min-[400px]:items-start min-[400px]:justify-between">
                <div className="min-w-0">
                  <h2 className="break-words text-[20px] font-semibold tracking-tight md:text-[22px]">
                    {localize(school.name, locale)}
                  </h2>
                  <p className="mt-1 text-[13px] text-mute">
                    {school.city}, {school.state}
                  </p>
                </div>
                <span className="w-fit shrink-0 rounded-full border border-line px-2.5 py-1 text-[11px] text-mute">
                  {school.kind === "university"
                    ? school.tagParticipates
                      ? t.explore.tagYes
                      : t.explore.tagNo
                    : t.explore.trackTransfer}
                </span>
              </div>
              {pathwaysBySchool.get(school.id)?.length ? (
                <p className="mt-4 text-[13px] text-mute">
                  {t.explore.pathways}: {pathwaysBySchool.get(school.id)?.length}
                </p>
              ) : null}
            </Link>
            {school.kind === "university" ? <AddToPortfolioButton schoolId={school.slug} /> : null}
          </article>
        ))}
      </div>
    </div>
  );
}
