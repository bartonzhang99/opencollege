"use client";

import { ApiError } from "@opencollege/api-client";
import type { AuthUser } from "@opencollege/shared";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { createLocalStorageTokenStorage } from "@opencollege/api-client";
import { api } from "@/lib/api";
import { clearProfile, saveProfile, saveProfileId } from "@/lib/profile-store";

type AuthMode = "signin" | "signup";

type AuthContextValue = {
  readonly user: AuthUser | null;
  readonly ready: boolean;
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
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState<AuthMode>("signin");

  const restoreLinkedProfile = useCallback(async (nextUser: AuthUser) => {
    if (!nextUser.profile_id) {
      return false;
    }
    try {
      const saved = await api().getMyProfile();
      saveProfile(saved.profile);
      saveProfileId(saved.id);
      return true;
    } catch {
      return false;
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const tokens = createLocalStorageTokenStorage(window.localStorage);
    const accessToken = await tokens.getAccessToken();
    if (!accessToken) {
      setUser(null);
      return null;
    }
    try {
      const me = await api().getMe();
      setUser(me);
      await restoreLinkedProfile(me);
      return me;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setUser(null);
        return null;
      }
      setUser(null);
      return null;
    }
  }, [restoreLinkedProfile]);

  useEffect(() => {
    void refreshUser().finally(() => setReady(true));
  }, [refreshUser]);

  const signOut = useCallback(async () => {
    try {
      await api().logout();
    } finally {
      clearProfile();
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      ready,
      modalOpen,
      modalMode,
      openAuth: (mode = "signin") => {
        setModalMode(mode);
        setModalOpen(true);
      },
      closeAuth: () => setModalOpen(false),
      setModalMode,
      refreshUser,
      signOut,
      restoreLinkedProfile,
    }),
    [user, ready, modalOpen, modalMode, refreshUser, signOut, restoreLinkedProfile],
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
