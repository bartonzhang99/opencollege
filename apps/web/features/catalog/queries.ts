import type { ExplorerQuery } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useCallback, useMemo } from "react";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";

// Public data that is the same for everyone and changes only with a data release.
const CATALOG = "catalog";
const CATALOG_STALE_MS = 5 * 60_000;

/** Keeps showing the previous result while new filters load. */
export function useSchools(filters: ExplorerQuery = {}) {
  return useQuery({
    queryKey: [CATALOG, "schools", filters],
    queryFn: () => api().explore(filters),
    staleTime: CATALOG_STALE_MS,
    placeholderData: keepPreviousData,
  });
}

export function useSchool(slug: string) {
  return useQuery({
    queryKey: [CATALOG, "school", slug],
    queryFn: () => api().institution(slug),
    staleTime: CATALOG_STALE_MS,
  });
}

export function usePricing() {
  return useQuery({
    queryKey: [CATALOG, "pricing"],
    queryFn: () => api().pricing(),
    staleTime: CATALOG_STALE_MS,
  });
}

export function useTransferOptions() {
  return useQuery({
    queryKey: [CATALOG, "transfer-options"],
    queryFn: () => api().getTransferTrackerOptions(),
    staleTime: CATALOG_STALE_MS,
  });
}

export function useSources() {
  return useQuery({
    queryKey: [CATALOG, "sources"],
    queryFn: () => api().knowledge(),
    staleTime: CATALOG_STALE_MS,
  });
}

/** Turns a school or major id into its name. Shows the id until the names load, or if they fail. */
export function useCatalogNames(): (id: string) => string {
  const { locale } = useLanguage();
  const schools = useSchools().data;
  const majors = useQuery({
    queryKey: [CATALOG, "majors"],
    queryFn: () => api().majors(),
    staleTime: CATALOG_STALE_MS,
  }).data;
  const names = useMemo(
    () =>
      new Map(
        [...(schools?.institutions ?? []), ...(majors?.majors ?? [])].map((item) => [item.id, item.name]),
      ),
    [schools, majors],
  );
  return useCallback(
    (id: string) => {
      const name = names.get(id);
      return name ? localize(name, locale) : id;
    },
    [names, locale],
  );
}
