import type { TransferTrackerOptionsDto, TransferTrackerPlanDto } from "@opencollege/api-client";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useAuth } from "@/features/auth/auth-provider";
import { api } from "@/lib/api";
import { currentOwner } from "@/lib/owner";
import { loadProfileId, saveProfileId } from "@/lib/profile-store";
import { createStore } from "@/lib/store";
import { keepProgress, toSaveRequest } from "./plan-updates";
import { createSaveQueue } from "./save-queue";

type Selection = {
  readonly ccId: string;
  readonly major: string;
  readonly targetSchools: readonly string[];
};

const SAVE_DELAY_MS = 220;

/**
 * Loads the transfer plan, applies edits at once and saves them in order.
 * It does not use a query, because a reply must never replace an edit that is still being saved.
 */
export function useTransferPlan() {
  const { ready } = useAuth();
  const [options, setOptions] = useState<TransferTrackerOptionsDto | null>(null);
  // Quick edits read the store, so that they build on each other between renders.
  const [planStore] = useState(() => createStore<TransferTrackerPlanDto | null>(null));
  const plan = useSyncExternalStore(planStore.subscribe, planStore.get, planStore.get);
  const [loadFailed, setLoadFailed] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [selectionFailed, setSelectionFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const selectionRef = useRef<Selection | null>(null);

  const [saves] = useState(() =>
    createSaveQueue<TransferTrackerPlanDto, TransferTrackerPlanDto>({
      delayMs: SAVE_DELAY_MS,
      send: async (next) => {
        const owner = currentOwner();
        const saved = await api().saveTransferTrackerProgress(
          toSaveRequest(next, next.profile_id ?? loadProfileId()),
        );
        if (saved.profile_id && currentOwner() === owner) {
          saveProfileId(saved.profile_id);
        }
        return saved;
      },
      onSaved: (saved) => {
        planStore.set(saved);
        setSaveFailed(false);
      },
      onError: () => setSaveFailed(true),
    }),
  );

  useEffect(() => {
    if (!ready) {
      return;
    }
    let cancelled = false;
    const load = async () => {
      try {
        const profileId = loadProfileId();
        const [loadedOptions, loadedPlan] = await Promise.all([
          api().getTransferTrackerOptions(),
          api().getTransferTrackerPlan(profileId ? { profileId } : {}),
        ]);
        if (cancelled) {
          return;
        }
        setOptions(loadedOptions);
        setLoadFailed(false);
        if (saves.isBusy()) {
          return;
        }
        planStore.set(loadedPlan);
        if (loadedPlan.profile_id) {
          saveProfileId(loadedPlan.profile_id);
        }
      } catch {
        if (!cancelled) {
          setLoadFailed(true);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [ready, loadAttempt, saves, planStore]);

  const updatePlan = (
    updater: (current: TransferTrackerPlanDto) => TransferTrackerPlanDto,
    immediate = false,
  ) => {
    const current = planStore.get();
    if (!current) {
      return;
    }
    const next = updater(current);
    planStore.set(next);
    saves.schedule(next, { immediate });
  };

  const currentSelection = (): Selection | null => {
    const current = planStore.get();
    return (
      selectionRef.current ??
      (current && {
        ccId: current.cc_id,
        major: current.major_slug,
        targetSchools: current.target_school_ids,
      })
    );
  };

  const changeSelection = async (patch: Partial<Selection>) => {
    const base = currentSelection();
    if (!base) {
      return;
    }
    const wanted = { ...base, ...patch };
    selectionRef.current = wanted;
    try {
      const profileId = planStore.get()?.profile_id ?? loadProfileId();
      const loaded = await api().getTransferTrackerPlan({
        ...(profileId ? { profileId } : {}),
        ...wanted,
      });
      if (selectionRef.current !== wanted) {
        return;
      }
      selectionRef.current = null;
      setSelectionFailed(false);
      updatePlan((current) => keepProgress(loaded, current));
    } catch {
      if (selectionRef.current === wanted) {
        selectionRef.current = null;
        setSelectionFailed(true);
      }
    }
  };

  const toggleTarget = (campusId: string) => {
    const targets = currentSelection()?.targetSchools ?? [];
    const next = targets.includes(campusId)
      ? targets.filter((id) => id !== campusId)
      : [...targets, campusId];
    if (next.length > 0) {
      void changeSelection({ targetSchools: next });
    }
  };

  return {
    options,
    plan,
    loadFailed,
    saveFailed,
    selectionFailed,
    retry: () => setLoadAttempt((attempt) => attempt + 1),
    updatePlan,
    changeSelection,
    toggleTarget,
  };
}
