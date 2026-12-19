import type { Locale, StudentProfile } from "@opencollege/shared";
import { z } from "zod";
import {
  counselorResponseSchema,
  explorerResponseSchema,
  institutionDetailSchema,
  kbStatusResponseSchema,
  majorsResponseSchema,
  pricingResponseSchema,
  roadmapSchema,
  type CounselorResponseDto,
  type ExplorerResponseDto,
  type InstitutionDetailDto,
  type KbStatusResponseDto,
  type MajorsResponseDto,
  type PricingResponseDto,
  type RoadmapDto,
} from "./schemas";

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

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type ApiClientOptions = {
  readonly baseUrl: string;
  readonly fetchImpl?: typeof fetch;
};

export class OpenCollegeClient {
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;

  constructor(options: ApiClientOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.fetchImpl = options.fetchImpl ?? fetch.bind(globalThis);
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

  private async get<T>(path: string, schema: z.ZodType<T>): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, {
      headers: { Accept: "application/json" },
    });
    return this.parse(response, schema);
  }

  private async post<T>(
    path: string,
    body: unknown,
    schema: z.ZodType<T>,
  ): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
    return this.parse(response, schema);
  }

  private async parse<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(response.status, `Request failed with ${response.status}`);
    }
    return schema.parse(payload);
  }
}

export function createClient(baseUrl: string): OpenCollegeClient {
  return new OpenCollegeClient({ baseUrl });
}
