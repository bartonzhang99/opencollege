import {
  createClient,
  createLocalStorageTokenStorage,
  type OpenCollegeClient,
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
    });
  }
  return browserClient;
}
