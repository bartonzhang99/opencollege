import type {
  AuthSession,
  AuthUser,
  CounselorQuotaError,
  Locale,
  StudentProfile,
} from "@opencollege/shared";
import {
  authSessionSchema,
  authUserSchema,
  counselorQuotaErrorSchema,
  tokenRefreshSchema,
} from "@opencollege/shared";
import { z } from "zod";
import {
  counselorResponseSchema,
  explorerResponseSchema,
  googleLoginRequestSchema,
  institutionDetailSchema,
  kbStatusResponseSchema,
  majorsResponseSchema,
  pricingResponseSchema,
  roadmapSchema,
  savedProfileResponseSchema,
  applicationPlanSchema,
  createApplicationPlanTaskRequestSchema,
  saveTransferProgressRequestSchema,
  setupApplicationPlanRequestSchema,
  transferTrackerOptionsSchema,
  transferTrackerPlanSchema,
  updateApplicationPlanTaskRequestSchema,
  type ApplicationPlanDto,
  type CounselorResponseDto,
  type CreateApplicationPlanTaskRequestDto,
  type ExplorerResponseDto,
  type GoogleLoginRequestDto,
  type InstitutionDetailDto,
  type KbStatusResponseDto,
  type MajorsResponseDto,
  type PricingResponseDto,
  type RoadmapDto,
  type SavedProfileResponseDto,
  type SaveTransferProgressRequestDto,
  type SetupApplicationPlanRequestDto,
  type TransferTrackerOptionsDto,
  type TransferTrackerPlanDto,
  type UpdateApplicationPlanTaskRequestDto,
} from "./schemas";
import type { TokenStorage } from "./token-storage";

export type TransferTrackerPlanQuery = {
  readonly profileId?: string;
  readonly ccId?: string;
  readonly major?: string;
  readonly targetSchools?: readonly string[];
};

export type ExplorerQuery = {
  readonly track?: "undergrad" | "cc_transfer";
  readonly q?: string;
  readonly major?: string;
  readonly tagOnly?: boolean;
  readonly collegeId?: string;
  readonly universityId?: string;
};

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;
  readonly quota: CounselorQuotaError | null;

  constructor(status: number, message: string, detail: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    const parsed = counselorQuotaErrorSchema.safeParse(detail);
    this.quota = parsed.success ? parsed.data : null;
  }
}

export type ApiClientOptions = {
  readonly baseUrl: string;
  readonly fetchImpl?: typeof fetch;
  readonly tokenStorage?: TokenStorage;
  readonly getAnonymousId?: () => string | null | Promise<string | null>;
  readonly getProfileId?: () => string | null | Promise<string | null>;
};

type RequestOptions = {
  readonly method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  readonly body?: unknown;
  readonly auth?: boolean;
  readonly retryOnUnauthorized?: boolean;
};

export class OpenCollegeClient {
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;
  private readonly tokenStorage: TokenStorage | undefined;
  private readonly getAnonymousId:
    | (() => string | null | Promise<string | null>)
    | undefined;
  private readonly getProfileId:
    | (() => string | null | Promise<string | null>)
    | undefined;
  private refreshInFlight: Promise<boolean> | null = null;

  constructor(options: ApiClientOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.fetchImpl = options.fetchImpl ?? fetch.bind(globalThis);
    this.tokenStorage = options.tokenStorage;
    this.getAnonymousId = options.getAnonymousId;
    this.getProfileId = options.getProfileId;
  }

  explore(query: ExplorerQuery = {}): Promise<ExplorerResponseDto> {
    const params = new URLSearchParams();
    if (query.track) params.set("track", query.track);
    if (query.q) params.set("q", query.q);
    if (query.major) params.set("major", query.major);
    if (query.tagOnly) params.set("tagOnly", "true");
    if (query.collegeId) params.set("collegeId", query.collegeId);
    if (query.universityId) params.set("universityId", query.universityId);
    const encoded = params.toString();
    const suffix = encoded.length > 0 ? `?${encoded}` : "";
    return this.get(`/api/explorer${suffix}`, explorerResponseSchema);
  }

  institution(slug: string): Promise<InstitutionDetailDto> {
    return this.get(`/api/institutions/${encodeURIComponent(slug)}`, institutionDetailSchema);
  }

  majors(): Promise<MajorsResponseDto> {
    return this.get("/api/majors", majorsResponseSchema);
  }

  roadmap(profile: StudentProfile): Promise<RoadmapDto> {
    return this.post("/api/roadmap", profile, roadmapSchema);
  }

  counselor(input: {
    readonly message: string;
    readonly locale: Locale;
    readonly profile?: StudentProfile;
  }): Promise<CounselorResponseDto> {
    return this.post("/api/counselor/chat", input, counselorResponseSchema);
  }

  pricing(): Promise<PricingResponseDto> {
    return this.get("/api/pricing", pricingResponseSchema);
  }

  knowledge(): Promise<KbStatusResponseDto> {
    return this.get("/api/kb/status", kbStatusResponseSchema);
  }

  async register(input: {
    readonly email: string;
    readonly password: string;
    readonly display_name?: string;
    readonly preferred_locale?: Locale;
    readonly claim_profile_id?: string;
  }): Promise<AuthSession> {
    const session = await this.request("/api/auth/register", authSessionSchema, {
      method: "POST",
      body: input,
      auth: false,
      retryOnUnauthorized: false,
    });
    await this.persistSession(session);
    return session;
  }

  async login(input: {
    readonly email: string;
    readonly password: string;
    readonly claim_profile_id?: string;
  }): Promise<AuthSession> {
    const session = await this.request("/api/auth/login", authSessionSchema, {
      method: "POST",
      body: input,
      auth: false,
      retryOnUnauthorized: false,
    });
    await this.persistSession(session);
    return session;
  }

  async loginWithGoogle(payload: GoogleLoginRequestDto): Promise<AuthSession> {
    const body = googleLoginRequestSchema.parse(payload);
    const session = await this.request("/api/auth/google", authSessionSchema, {
      method: "POST",
      body,
      auth: false,
      retryOnUnauthorized: false,
    });
    await this.persistSession(session);
    return session;
  }

  async refresh(): Promise<boolean> {
    return this.refreshTokens();
  }

  async logout(): Promise<void> {
    const refreshToken = this.tokenStorage
      ? await this.tokenStorage.getRefreshToken()
      : null;
    try {
      if (refreshToken) {
        await this.request("/api/auth/logout", z.null(), {
          method: "POST",
          body: { refresh_token: refreshToken },
          auth: false,
          retryOnUnauthorized: false,
        });
      }
    } finally {
      if (this.tokenStorage) {
        await this.tokenStorage.clear();
      }
    }
  }

  getMe(): Promise<AuthUser> {
    return this.get("/api/auth/me", authUserSchema);
  }

  async saveProfile(profile: StudentProfile): Promise<SavedProfileResponseDto> {
    return this.request("/api/profiles", savedProfileResponseSchema, {
      method: "POST",
      body: profile,
    });
  }

  getProfile(profileId: string): Promise<SavedProfileResponseDto> {
    return this.get(
      `/api/profiles/${encodeURIComponent(profileId)}`,
      savedProfileResponseSchema,
    );
  }

  getMyProfile(): Promise<SavedProfileResponseDto> {
    return this.get("/api/profiles/me", savedProfileResponseSchema);
  }

  getTransferTrackerOptions(): Promise<TransferTrackerOptionsDto> {
    return this.get("/api/transfer-tracker/options", transferTrackerOptionsSchema);
  }

  getTransferTrackerPlan(query: TransferTrackerPlanQuery = {}): Promise<TransferTrackerPlanDto> {
    const params = new URLSearchParams();
    if (query.profileId) params.set("profile_id", query.profileId);
    if (query.ccId) params.set("cc_id", query.ccId);
    if (query.major) params.set("major", query.major);
    if (query.targetSchools && query.targetSchools.length > 0) {
      params.set("target_schools", query.targetSchools.join(","));
    }
    const encoded = params.toString();
    const suffix = encoded.length > 0 ? `?${encoded}` : "";
    return this.get(`/api/transfer-tracker/plan${suffix}`, transferTrackerPlanSchema);
  }

  saveTransferTrackerProgress(
    input: SaveTransferProgressRequestDto,
  ): Promise<TransferTrackerPlanDto> {
    const payload = saveTransferProgressRequestSchema.parse(input);
    return this.request("/api/transfer-tracker/progress", transferTrackerPlanSchema, {
      method: "PUT",
      body: payload,
    });
  }

  getApplicationPlan(profileId?: string): Promise<ApplicationPlanDto> {
    const suffix = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
    return this.get(`/api/plan${suffix}`, applicationPlanSchema);
  }

  setupApplicationPlan(input: SetupApplicationPlanRequestDto): Promise<ApplicationPlanDto> {
    const payload = setupApplicationPlanRequestSchema.parse(input);
    return this.request("/api/plan/setup", applicationPlanSchema, {
      method: "POST",
      body: payload,
    });
  }

  updateApplicationPlanTask(
    taskId: string,
    input: UpdateApplicationPlanTaskRequestDto,
  ): Promise<ApplicationPlanDto> {
    const payload = updateApplicationPlanTaskRequestSchema.parse(input);
    return this.request(`/api/plan/tasks/${encodeURIComponent(taskId)}`, applicationPlanSchema, {
      method: "PATCH",
      body: payload,
    });
  }

  createApplicationPlanTask(input: CreateApplicationPlanTaskRequestDto): Promise<ApplicationPlanDto> {
    const payload = createApplicationPlanTaskRequestSchema.parse(input);
    return this.request("/api/plan/tasks", applicationPlanSchema, {
      method: "POST",
      body: payload,
    });
  }

  deleteApplicationPlanTask(taskId: string, profileId?: string): Promise<ApplicationPlanDto> {
    const suffix = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
    return this.request(
      `/api/plan/tasks/${encodeURIComponent(taskId)}${suffix}`,
      applicationPlanSchema,
      { method: "DELETE" },
    );
  }

  private async persistSession(session: AuthSession): Promise<void> {
    if (!this.tokenStorage) {
      return;
    }
    await this.tokenStorage.setTokens({
      accessToken: session.access_token,
      refreshToken: session.refresh_token,
    });
  }

  private async get<T>(path: string, schema: z.ZodType<T>): Promise<T> {
    return this.request(path, schema, { method: "GET" });
  }

  private async post<T>(
    path: string,
    body: unknown,
    schema: z.ZodType<T>,
  ): Promise<T> {
    return this.request(path, schema, { method: "POST", body });
  }

  private async request<T>(
    path: string,
    schema: z.ZodType<T>,
    options: RequestOptions = {},
  ): Promise<T> {
    const response = await this.send(path, options);
    if (
      response.status === 401 &&
      options.retryOnUnauthorized !== false &&
      this.tokenStorage
    ) {
      const refreshed = await this.refreshTokens();
      if (refreshed) {
        const retried = await this.send(path, options);
        return this.parse(retried, schema);
      }
    }
    return this.parse(response, schema);
  }

  private async send(path: string, options: RequestOptions): Promise<Response> {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
    }
    if (options.auth !== false && this.tokenStorage) {
      const accessToken = await this.tokenStorage.getAccessToken();
      if (accessToken) {
        headers.Authorization = `Bearer ${accessToken}`;
      }
    }
    if (this.getAnonymousId) {
      const anonymousId = await this.getAnonymousId();
      if (anonymousId) {
        headers["X-Anonymous-Id"] = anonymousId;
      }
    }
    if (this.getProfileId && path === "/api/profiles") {
      const profileId = await this.getProfileId();
      if (profileId) {
        headers["X-Profile-Id"] = profileId;
      }
    }
    const init: RequestInit = {
      method: options.method ?? "GET",
      headers,
    };
    if (options.body !== undefined) {
      init.body = JSON.stringify(options.body);
    }
    return this.fetchImpl(`${this.baseUrl}${path}`, init);
  }

  private async refreshTokens(): Promise<boolean> {
    if (!this.tokenStorage) {
      return false;
    }
    if (this.refreshInFlight) {
      return this.refreshInFlight;
    }
    this.refreshInFlight = this.performRefresh().finally(() => {
      this.refreshInFlight = null;
    });
    return this.refreshInFlight;
  }

  private async performRefresh(): Promise<boolean> {
    if (!this.tokenStorage) {
      return false;
    }
    const refreshToken = await this.tokenStorage.getRefreshToken();
    if (!refreshToken) {
      return false;
    }
    const response = await this.send("/api/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
      auth: false,
    });
    if (!response.ok) {
      await this.tokenStorage.clear();
      return false;
    }
    const payload: unknown = await response.json().catch(() => null);
    const parsed = tokenRefreshSchema.safeParse(payload);
    if (!parsed.success) {
      await this.tokenStorage.clear();
      return false;
    }
    await this.tokenStorage.setTokens({
      accessToken: parsed.data.access_token,
      refreshToken: parsed.data.refresh_token,
    });
    return true;
  }

  private async parse<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
    if (response.status === 204) {
      return schema.parse(null);
    }
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const detail =
        payload && typeof payload === "object" && "detail" in payload
          ? (payload as { detail: unknown }).detail
          : payload;
      throw new ApiError(
        response.status,
        `Request failed with ${response.status}`,
        detail,
      );
    }
    return schema.parse(payload);
  }
}

export function createClient(
  baseUrl: string,
  options: Omit<ApiClientOptions, "baseUrl"> = {},
): OpenCollegeClient {
  return new OpenCollegeClient({ baseUrl, ...options });
}
