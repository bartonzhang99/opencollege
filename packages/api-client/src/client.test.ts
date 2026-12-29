import { describe, expect, it, vi } from "vitest";
import { createClient, type ApiClientOptions } from "./client";
import { createMemoryTokenStorage } from "./token-storage";

const PLANS = { plans: [] };
const TOKENS = { access_token: "new-access", refresh_token: "new-refresh", token_type: "bearer" };

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

type FakeRequest = { readonly path: string; readonly method: string; readonly token: string | null };

function setup(
  answer: (request: FakeRequest) => Response | Promise<Response>,
  options: Partial<ApiClientOptions> = {},
) {
  const requests: FakeRequest[] = [];
  const storage = createMemoryTokenStorage({
    accessToken: "old-access",
    refreshToken: "old-refresh",
  });
  const onSessionEnded = vi.fn();
  const fetchImpl: typeof fetch = async (input, init) => {
    const request = {
      path: new URL(String(input)).pathname,
      method: init?.method ?? "GET",
      token: new Headers(init?.headers).get("authorization"),
    };
    requests.push(request);
    return answer(request);
  };
  const client = createClient("http://api.test", {
    fetchImpl,
    tokenStorage: storage,
    onSessionEnded,
    ...options,
  });
  const refreshes = () => requests.filter((request) => request.path === "/api/auth/refresh").length;
  return { client, storage, requests, refreshes, onSessionEnded };
}

const isRefresh = (request: FakeRequest) => request.path === "/api/auth/refresh";
const acceptsNewToken = (request: FakeRequest) =>
  request.token === "Bearer new-access" ? json(200, PLANS) : json(401, {});

describe("session renewal", () => {
  it("renews once for requests that fail together, then repeats them", async () => {
    const { client, storage, refreshes } = setup((request) =>
      isRefresh(request) ? json(200, TOKENS) : acceptsNewToken(request),
    );
    await Promise.all([client.pricing(), client.pricing()]);
    expect(refreshes()).toBe(1);
    expect(storage.snapshot()).toEqual({ accessToken: "new-access", refreshToken: "new-refresh" });
  });

  it.each([500, 503, 429])("keeps the session when renewal answers %i", async (status) => {
    const { client, storage, onSessionEnded } = setup((request) =>
      json(isRefresh(request) ? status : 401, {}),
    );
    await expect(client.pricing()).rejects.toMatchObject({ status });
    expect(storage.snapshot()?.refreshToken).toBe("old-refresh");
    expect(onSessionEnded).not.toHaveBeenCalled();
  });

  it("keeps the session when the network fails during renewal", async () => {
    const { client, storage } = setup((request) => {
      if (isRefresh(request)) {
        throw new TypeError("Failed to fetch");
      }
      return json(401, {});
    });
    await expect(client.pricing()).rejects.toThrow("Failed to fetch");
    expect(storage.snapshot()?.refreshToken).toBe("old-refresh");
  });

  it.each([401, 422])("ends a session rejected with %i and reads again signed out", async (status) => {
    const { client, storage, onSessionEnded } = setup((request) => {
      if (isRefresh(request)) {
        return json(status, {});
      }
      return request.token ? json(401, {}) : json(200, PLANS);
    });
    await expect(client.pricing()).resolves.toEqual(PLANS);
    expect(storage.snapshot()).toBeNull();
    expect(onSessionEnded).toHaveBeenCalledOnce();
  });

  it("does not end a session for a visitor who never signed in", async () => {
    const { client, storage, refreshes, onSessionEnded } = setup(() => json(401, {}));
    await storage.clear();
    await expect(client.pricing()).rejects.toMatchObject({ status: 401 });
    expect(refreshes()).toBe(0);
    expect(onSessionEnded).not.toHaveBeenCalled();
  });

  it("does not repeat a write as a signed-out visitor", async () => {
    const { client, requests } = setup(() => json(401, {}));
    await expect(client.renamePortfolio("p1", { name: "UCs" })).rejects.toMatchObject({
      status: 401,
    });
    expect(requests.filter((request) => request.method === "PATCH")).toHaveLength(1);
  });

  it("uses the session another tab renewed while this one waited", async () => {
    const { client, storage, refreshes } = setup(acceptsNewToken, {
      withRefreshLock: async (renew) => {
        await storage.setTokens({ accessToken: "new-access", refreshToken: "new-refresh" });
        return renew();
      },
    });
    await expect(client.pricing()).resolves.toEqual(PLANS);
    expect(refreshes()).toBe(0);
  });

  it("keeps a session another tab saved while this renewal was rejected", async () => {
    const { client, storage, onSessionEnded } = setup(async (request) => {
      if (isRefresh(request)) {
        await storage.setTokens({ accessToken: "new-access", refreshToken: "new-refresh" });
        return json(401, {});
      }
      return acceptsNewToken(request);
    });
    await expect(client.pricing()).resolves.toEqual(PLANS);
    expect(storage.snapshot()?.refreshToken).toBe("new-refresh");
    expect(onSessionEnded).not.toHaveBeenCalled();
  });
});
