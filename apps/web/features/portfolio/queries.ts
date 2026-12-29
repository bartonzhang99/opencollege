import { ApiError, type PortfolioMutationDto, type RoadmapDto } from "@opencollege/api-client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { api } from "@/lib/api";
import { currentOwner, PERSONAL_KEY, VISITOR } from "@/lib/owner";
import { loadProfile, loadProfileId, saveProfile, saveProfileId } from "@/lib/profile-store";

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

/** Stores the profile id from an answer, unless someone else signed in or out while waiting. */
function rememberProfileId(owner: string, profileId: string | null): void {
  if (profileId && currentOwner() === owner) {
    saveProfileId(profileId);
  }
}

export function usePortfolios() {
  const { ready } = useAuth();
  const owner = useOwner();
  return useQuery({
    queryKey: keys.dashboard(owner),
    enabled: ready,
    queryFn: async () => {
      const dashboard = await api().getPortfolios(loadProfileId() ?? undefined);
      rememberProfileId(owner, dashboard.profile_id);
      return dashboard;
    },
  });
}

export function usePortfolio(portfolioId: string) {
  const { ready } = useAuth();
  const owner = useOwner();
  return useQuery({
    queryKey: keys.workspace(owner, portfolioId),
    enabled: ready,
    queryFn: async () => {
      const workspace = await api().getPortfolio(portfolioId, loadProfileId() ?? undefined);
      rememberProfileId(owner, workspace.profile_id);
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
      if (currentOwner() !== owner) {
        return saved;
      }
      // A load that started before the change must not put the old data back.
      await queryClient.cancelQueries({ queryKey: keys.all(owner) });
      queryClient.setQueryData(keys.dashboard(owner), saved.dashboard);
      if (saved.workspace) {
        queryClient.setQueryData(keys.workspace(owner, saved.workspace.portfolio.id), saved.workspace);
      }
      rememberProfileId(owner, saved.dashboard.profile_id);
      return saved;
    },
    [queryClient, owner],
  );
}

async function loadRoadmap(
  owner: string,
  linkedProfileId: string | null,
): Promise<RoadmapDto | null> {
  let profile = loadProfile();
  if (!profile && linkedProfileId) {
    try {
      const saved = await api().getMyProfile();
      if (currentOwner() !== owner) {
        return null;
      }
      saveProfile(saved.profile);
      saveProfileId(saved.id);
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
  const owner = useOwner();
  const linkedProfileId = user?.profile_id ?? null;
  return useQuery({
    queryKey: keys.roadmap(owner, linkedProfileId),
    enabled: ready,
    queryFn: () => loadRoadmap(owner, linkedProfileId),
  });
}
