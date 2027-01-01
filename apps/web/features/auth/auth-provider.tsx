"use client";

import {
  ACCESS_TOKEN_STORAGE_KEY,
  ApiError,
  createLocalStorageTokenStorage,
} from "@opencollege/api-client";
import type { AuthUser } from "@opencollege/shared";
import { useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, onSessionEnded } from "@/lib/api";
import { currentOwner, PERSONAL_KEY, setCurrentOwner, VISITOR } from "@/lib/owner";
import { clearProfile, saveProfile, saveProfileId } from "@/lib/profile-store";

type AuthMode = "signin" | "signup" | "reset" | "verify";

const RECONNECT_DELAYS_MS = [2_000, 5_000, 15_000, 30_000];

type AuthContextValue = {
  readonly user: AuthUser | null;
  /** False until the first check of the saved session finishes. */
  readonly ready: boolean;
  /** True only when there is no session. An unreachable server does not count as signed out. */
  readonly signedOut: boolean;
  /** A saved session exists, but the server could not confirm it yet. */
  readonly reconnecting: boolean;
  /** The server ended the session, so the person did not choose to sign out. */
  readonly sessionEnded: boolean;
  readonly modalOpen: boolean;
  readonly modalMode: AuthMode;
  readonly openAuth: (mode?: AuthMode) => void;
  readonly closeAuth: () => void;
  readonly setModalMode: (mode: AuthMode) => void;
  readonly refreshUser: () => Promise<AuthUser | null>;
  readonly signOut: () => Promise<void>;
  readonly restoreLinkedProfile: (user: AuthUser) => Promise<boolean>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { readonly children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);
  const [failedChecks, setFailedChecks] = useState(0);
  const [sessionEnded, setSessionEnded] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState<AuthMode>("signin");

  const restoreLinkedProfile = useCallback(async (nextUser: AuthUser) => {
    if (!nextUser.profile_id) {
      return false;
    }
    saveProfileId(nextUser.profile_id);
    try {
      const saved = await api().getMyProfile();
      saveProfile(saved.profile);
      saveProfileId(saved.id);
      return true;
    } catch {
      return false;
    }
  }, []);

  /** Call this before storing anything for the next person, who must not see the last one's data. */
  const switchOwner = useCallback(
    (next: string) => {
      const previous = currentOwner();
      if (next !== previous) {
        setCurrentOwner(next);
        queryClient.removeQueries({ queryKey: [PERSONAL_KEY, previous] });
      }
    },
    [queryClient],
  );

  const refreshUser = useCallback(async () => {
    const tokens = createLocalStorageTokenStorage(window.localStorage);
    const accessToken = await tokens.getAccessToken();
    if (!accessToken) {
      switchOwner(VISITOR);
      setUser(null);
      setFailedChecks(0);
      return null;
    }
    try {
      const me = await api().getMe();
      switchOwner(me.id);
      // Pages load as soon as the user is set, so point this device at the account's profile first.
      await restoreLinkedProfile(me);
      setUser(me);
      setSessionEnded(false);
      setFailedChecks(0);
      return me;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        switchOwner(VISITOR);
        setUser(null);
        setFailedChecks(0);
        return null;
      }
      setFailedChecks((count) => count + 1);
      return null;
    }
  }, [restoreLinkedProfile, switchOwner]);

  useEffect(() => {
    void refreshUser().finally(() => setReady(true));
  }, [refreshUser]);

  useEffect(
    () =>
      onSessionEnded(() => {
        switchOwner(VISITOR);
        clearProfile();
        setUser(null);
        setFailedChecks(0);
        setSessionEnded(true);
      }),
    [switchOwner],
  );

  useEffect(() => {
    // Another tab signed in or out. A renewed token replaces the old one, so it is not a change.
    const onStorage = (event: StorageEvent) => {
      const isSignInChange =
        event.key === ACCESS_TOKEN_STORAGE_KEY && (event.oldValue === null) !== (event.newValue === null);
      if (isSignInChange || event.key === null) {
        void refreshUser();
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [refreshUser]);

  useEffect(() => {
    if (failedChecks === 0) {
      return;
    }
    const delay = RECONNECT_DELAYS_MS[Math.min(failedChecks, RECONNECT_DELAYS_MS.length) - 1];
    const timer = window.setTimeout(() => void refreshUser(), delay);
    return () => window.clearTimeout(timer);
  }, [failedChecks, refreshUser]);

  const openAuth = useCallback((mode: AuthMode = "signin") => {
    setModalMode(mode);
    setModalOpen(true);
  }, []);
  const closeAuth = useCallback(() => setModalOpen(false), []);

  const signOut = useCallback(async () => {
    try {
      await api().logout();
    } catch {
      // The tokens on this device are already cleared, so the person is signed out here.
    }
    switchOwner(VISITOR);
    clearProfile();
    setUser(null);
    setFailedChecks(0);
  }, [switchOwner]);

  const reconnecting = !user && failedChecks > 0;
  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      ready,
      signedOut: ready && !user && !reconnecting,
      reconnecting,
      sessionEnded,
      modalOpen,
      modalMode,
      openAuth,
      closeAuth,
      setModalMode,
      refreshUser,
      signOut,
      restoreLinkedProfile,
    }),
    [user, ready, reconnecting, sessionEnded, modalOpen, modalMode, openAuth, closeAuth, refreshUser, signOut, restoreLinkedProfile],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return value;
}
