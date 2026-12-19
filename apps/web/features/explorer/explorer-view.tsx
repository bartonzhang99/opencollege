"use client";

import type { ExplorerResponseDto, TransferPathwayDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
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
  const [error, setError] = useState<string | null>(null);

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
          setError(null);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Unable to load campuses.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [track, query, major, tagOnly]);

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
    <div className="mx-auto max-w-6xl px-5 py-16 fade-up">
      <h1 className="text-[40px] font-semibold tracking-tight">{t.explore.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.explore.subtitle}</p>

      <div className="mt-10 flex flex-col gap-3 md:flex-row md:items-center">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={t.explore.search}
          className="h-11 flex-1 rounded-full border border-line bg-white px-4 text-[14px] outline-none focus:border-ink"
        />
        <select
          value={track}
          onChange={(event) => setTrack(event.target.value as TrackFilter)}
          className="h-11 rounded-full border border-line bg-white px-4 text-[14px]"
        >
          <option value="all">{t.explore.trackAll}</option>
          <option value="undergrad">{t.explore.trackUndergrad}</option>
          <option value="cc_transfer">{t.explore.trackTransfer}</option>
        </select>
        <select
          value={major}
          onChange={(event) => setMajor(event.target.value)}
          className="h-11 rounded-full border border-line bg-white px-4 text-[14px]"
        >
          <option value="">{t.explore.majorAll}</option>
          <option value="computer-science">{t.majors["computer-science"]}</option>
          <option value="economics">{t.majors.economics}</option>
          <option value="data-science">{t.majors["data-science"]}</option>
        </select>
        <label className="flex h-11 items-center gap-2 rounded-full border border-line bg-white px-4 text-[13px]">
          <input
            type="checkbox"
            checked={tagOnly}
            onChange={(event) => setTagOnly(event.target.checked)}
          />
          {t.explore.tagOnly}
        </label>
      </div>

      {error ? <p className="mt-8 text-[14px] text-mute">{error}</p> : null}
      {data && data.institutions.length === 0 ? (
        <p className="mt-12 text-[15px] text-mute">{t.explore.empty}</p>
      ) : null}

      <div className="mt-10 grid gap-4 md:grid-cols-2">
        {data?.institutions.map((school) => (
          <Link
            key={school.id}
            href={`/explore/${school.slug}`}
            className="rounded-3xl border border-line bg-white p-6 transition hover:border-ink"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-[22px] font-semibold tracking-tight">
                  {localize(school.name, locale)}
                </h2>
                <p className="mt-1 text-[13px] text-mute">
                  {school.city}, {school.state}
                </p>
              </div>
              <span className="rounded-full border border-line px-2.5 py-1 text-[11px] text-mute">
                {school.kind === "university"
                  ? school.tagParticipates
                    ? t.explore.tagYes
                    : t.explore.tagNo
                  : t.explore.trackTransfer}
              </span>
            </div>
            {pathwaysBySchool.get(school.id)?.length ? (
              <p className="mt-5 text-[13px] text-mute">
                {t.explore.pathways}: {pathwaysBySchool.get(school.id)?.length}
              </p>
            ) : null}
          </Link>
        ))}
      </div>
    </div>
  );
}
