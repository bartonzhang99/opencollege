import type { AuthTokens } from "@opencollege/shared";

export type TokenStorage = {
  getAccessToken(): string | null | Promise<string | null>;
  getRefreshToken(): string | null | Promise<string | null>;
  setTokens(tokens: AuthTokens): void | Promise<void>;
  clear(): void | Promise<void>;
};

export type MemoryTokenStorage = TokenStorage & {
  snapshot(): AuthTokens | null;
};

/** Present in the browser's localStorage only while someone is signed in. */
export const ACCESS_TOKEN_STORAGE_KEY = "opencollege.access_token";
const REFRESH_KEY = "opencollege.refresh_token";

export function createMemoryTokenStorage(
  initial: AuthTokens | null = null,
): MemoryTokenStorage {
  let current = initial;
  return {
    getAccessToken: () => current?.accessToken ?? null,
    getRefreshToken: () => current?.refreshToken ?? null,
    setTokens: (tokens) => {
      current = tokens;
    },
    clear: () => {
      current = null;
    },
    snapshot: () => current,
  };
}

export type KeyValueStorage = {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
};

export function createLocalStorageTokenStorage(
  storage: KeyValueStorage,
): TokenStorage {
  return {
    getAccessToken: () => storage.getItem(ACCESS_TOKEN_STORAGE_KEY),
    getRefreshToken: () => storage.getItem(REFRESH_KEY),
    setTokens: (tokens) => {
      storage.setItem(ACCESS_TOKEN_STORAGE_KEY, tokens.accessToken);
      storage.setItem(REFRESH_KEY, tokens.refreshToken);
    },
    clear: () => {
      storage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
      storage.removeItem(REFRESH_KEY);
    },
  };
}
