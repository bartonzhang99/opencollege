import {
  createClient,
  createLocalStorageTokenStorage,
  type OpenCollegeClient,
  type RefreshLock,
} from "@opencollege/api-client";
import { getAnonymousId, loadProfileId } from "@/lib/profile-store";

export function apiBaseUrl(): string {
  const publicUrl = process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL;
  if (publicUrl) {
    return publicUrl.replace(/\/$/, "");
  }
  if (typeof window === "undefined") {
    return "http://127.0.0.1:8000";
  }
  return "/backend";
}

const sessionEndedListeners = new Set<() => void>();

/** Runs `listener` when the server rejects the saved session. Returns the unsubscribe function. */
export function onSessionEnded(listener: () => void): () => void {
  sessionEndedListeners.add(listener);
  return () => {
    sessionEndedListeners.delete(listener);
  };
}

// Refresh tokens work once, so two tabs that renew together would sign each other out.
// Web Locks needs HTTPS or localhost; without it, the client still re-reads the saved tokens.
const takeTurnsAcrossTabs: RefreshLock = async (renew) =>
  "locks" in navigator ? await navigator.locks.request("opencollege.refresh", renew) : renew();

let browserClient: OpenCollegeClient | null = null;
let serverClient: OpenCollegeClient | null = null;

export function api(): OpenCollegeClient {
  if (typeof window === "undefined") {
    if (!serverClient) {
      serverClient = createClient(apiBaseUrl());
    }
    return serverClient;
  }
  if (!browserClient) {
    browserClient = createClient(apiBaseUrl(), {
      tokenStorage: createLocalStorageTokenStorage(window.localStorage),
      getAnonymousId: () => getAnonymousId(),
      getProfileId: () => loadProfileId(),
      withRefreshLock: takeTurnsAcrossTabs,
      onSessionEnded: () => sessionEndedListeners.forEach((listener) => listener()),
    });
  }
  return browserClient;
}
