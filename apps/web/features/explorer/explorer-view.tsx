"use client";

import type { TransferPathwayDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import Link from "next/link";
import { useMemo, useState } from "react";
import { Card } from "@/components/ui/card";
import { LoadError } from "@/components/ui/load-error";
import { ToggleButton } from "@/components/ui/toggle-button";
import { AddToPortfolioButton } from "@/features/portfolio/add-to-portfolio-button";
import { useSchools } from "@/features/catalog/queries";
import { useLanguage } from "@/features/language/language-provider";
import { useDebounced } from "@/lib/use-debounced";

const SEARCH_DELAY_MS = 250;

type TrackFilter = "all" | "undergrad" | "cc_transfer";

export function ExplorerView() {
  const { t, locale } = useLanguage();
  const [track, setTrack] = useState<TrackFilter>("all");
  const [query, setQuery] = useState("");
  const [major, setMajor] = useState("");
  const [tagOnly, setTagOnly] = useState(false);
  const search = useDebounced(query.trim(), SEARCH_DELAY_MS);
  const { data, isError, refetch } = useSchools({
    ...(track === "all" ? {} : { track }),
    ...(search ? { q: search } : {}),
    ...(major ? { major } : {}),
    ...(tagOnly ? { tagOnly: true } : {}),
  });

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
        <ToggleButton size="lg" pressed={tagOnly} onClick={() => setTagOnly((current) => !current)}>
          {t.explore.tagOnly}
        </ToggleButton>
      </div>

      {isError ? <LoadError message={t.explore.error} onRetry={refetch} /> : null}
      {data && data.institutions.length === 0 ? (
        <p className="mt-12 text-[15px] text-mute">{t.explore.empty}</p>
      ) : null}

      <div className="mt-8 grid gap-3 md:grid-cols-2 md:gap-4">
        {data?.institutions.map((school) => (
          <Card as="article" key={school.id} padding="large" className="transition hover:border-ink">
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
          </Card>
        ))}
      </div>
    </div>
  );
}
