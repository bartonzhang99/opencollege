import { ApiError, type PortfolioMutationDto, type RoadmapDto } from "@opencollege/api-client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { api } from "@/lib/api";
import { loadProfile, loadProfileId, saveProfile, saveProfileId } from "@/lib/profile-store";
import { PERSONAL_KEY, VISITOR } from "@/lib/query-provider";

const keys = {
  all: (owner: string) => [PERSONAL_KEY, owner, "portfolios"] as const,
  dashboard: (owner: string) => [...keys.all(owner), "dashboard"] as const,
  workspace: (owner: string, id: string) => [...keys.all(owner), "workspace", id] as const,
  roadmap: (owner: string, profileId: string | null) =>
    [PERSONAL_KEY, owner, "roadmap", profileId] as const,
};

function useOwner(): string {
  return useAuth().user?.id ?? VISITOR;
}

// A query is aborted when its page closes or the person signs out. Its answer must not be stored
// after that, or the next person on this device would get this one's profile id.
export function usePortfolios() {
  const { ready } = useAuth();
  return useQuery({
    queryKey: keys.dashboard(useOwner()),
    enabled: ready,
    queryFn: async ({ signal }) => {
      const dashboard = await api().getPortfolios(loadProfileId() ?? undefined);
      if (dashboard.profile_id && !signal.aborted) {
        saveProfileId(dashboard.profile_id);
      }
      return dashboard;
    },
  });
}

export function usePortfolio(portfolioId: string) {
  const { ready } = useAuth();
  return useQuery({
    queryKey: keys.workspace(useOwner(), portfolioId),
    enabled: ready,
    queryFn: async ({ signal }) => {
      const workspace = await api().getPortfolio(portfolioId, loadProfileId() ?? undefined);
      if (!signal.aborted) {
        saveProfileId(workspace.profile_id);
      }
      return workspace;
    },
  });
}

/** Runs a change and puts the dashboard and portfolio it returns on every screen that shows them. */
export function usePortfolioChange() {
  const queryClient = useQueryClient();
  const owner = useOwner();
  return useCallback(
    async (change: (profile: { profile_id?: string }) => Promise<PortfolioMutationDto>) => {
      const profileId = loadProfileId();
      const saved = await change(profileId ? { profile_id: profileId } : {});
      // A load that started before the change must not put the old data back.
      await queryClient.cancelQueries({ queryKey: keys.all(owner) });
      queryClient.setQueryData(keys.dashboard(owner), saved.dashboard);
      if (saved.workspace) {
        queryClient.setQueryData(keys.workspace(owner, saved.workspace.portfolio.id), saved.workspace);
      }
      if (saved.dashboard.profile_id) {
        saveProfileId(saved.dashboard.profile_id);
      }
      return saved;
    },
    [queryClient, owner],
  );
}

async function loadRoadmap(
  linkedProfileId: string | null,
  signal: AbortSignal,
): Promise<RoadmapDto | null> {
  let profile = loadProfile();
  if (!profile && linkedProfileId) {
    try {
      const saved = await api().getMyProfile();
      if (!signal.aborted) {
        saveProfile(saved.profile);
        saveProfileId(saved.id);
      }
      profile = saved.profile;
    } catch (error) {
      // A new account is linked to a profile before it has any answers to plan from.
      if (error instanceof ApiError && error.status === 404) {
        return null;
      }
      throw error;
    }
  }
  return profile ? api().roadmap(profile) : null;
}

/** The course roadmap, or null when the student has not answered the onboarding questions. */
export function useRoadmap() {
  const { user, ready } = useAuth();
  const linkedProfileId = user?.profile_id ?? null;
  return useQuery({
    queryKey: keys.roadmap(useOwner(), linkedProfileId),
    enabled: ready,
    queryFn: ({ signal }) => loadRoadmap(linkedProfileId, signal),
  });
}
