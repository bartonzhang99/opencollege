import {
  authSessionSchema,
  authUserSchema,
  studentProfileSchema,
  tokenRefreshSchema,
} from "@opencollege/shared";
import { describe, expect, it } from "vitest";
import { z } from "zod";
import openapi from "../openapi.json";
import { compareWithApi, type ApiSchema } from "./contract-check";
import clientSource from "./client.ts?raw";
import * as schemas from "./schemas";

type Endpoint = readonly [
  operation: string,
  checks: { readonly request?: z.ZodTypeAny; readonly response?: z.ZodTypeAny },
];

const plan = schemas.applicationPlanSchema;
const mutation = schemas.portfolioMutationSchema;
const savedProfile = schemas.savedProfileResponseSchema;

const ENDPOINTS: readonly Endpoint[] = [
  ["get /api/explorer", { response: schemas.explorerResponseSchema }],
  ["get /api/institutions/{slug}", { response: schemas.institutionDetailSchema }],
  ["get /api/majors", { response: schemas.majorsResponseSchema }],
  ["post /api/roadmap", { request: studentProfileSchema, response: schemas.roadmapSchema }],
  [
    "post /api/counselor/chat",
    { request: schemas.counselorRequestSchema, response: schemas.counselorResponseSchema },
  ],
  ["get /api/pricing", { response: schemas.pricingResponseSchema }],
  ["get /api/kb/status", { response: schemas.kbStatusResponseSchema }],
  ["post /api/auth/register", { response: authSessionSchema }],
  ["post /api/auth/login", { response: authSessionSchema }],
  [
    "post /api/auth/google",
    { request: schemas.googleLoginRequestSchema, response: authSessionSchema },
  ],
  ["post /api/auth/email/send-code", {}],
  ["post /api/auth/email/verify", { request: schemas.verifyEmailRequestSchema, response: authUserSchema }],
  ["post /api/auth/password/forgot", { request: schemas.forgotPasswordRequestSchema }],
  [
    "post /api/auth/password/reset",
    { request: schemas.resetPasswordRequestSchema, response: authSessionSchema },
  ],
  ["post /api/auth/refresh", { response: tokenRefreshSchema }],
  ["post /api/auth/logout", {}],
  ["get /api/auth/me", { response: authUserSchema }],
  ["post /api/profiles", { request: studentProfileSchema, response: savedProfile }],
  ["get /api/profiles/me", { response: savedProfile }],
  ["get /api/profiles/{profile_id}", { response: savedProfile }],
  ["get /api/transfer-tracker/options", { response: schemas.transferTrackerOptionsSchema }],
  ["get /api/transfer-tracker/plan", { response: schemas.transferTrackerPlanSchema }],
  [
    "put /api/transfer-tracker/progress",
    {
      request: schemas.saveTransferProgressRequestSchema,
      response: schemas.transferTrackerPlanSchema,
    },
  ],
  ["get /api/plan", { response: plan }],
  ["post /api/plan/setup", { request: schemas.setupApplicationPlanRequestSchema, response: plan }],
  [
    "post /api/plan/tasks",
    { request: schemas.createApplicationPlanTaskRequestSchema, response: plan },
  ],
  [
    "patch /api/plan/tasks/{task_id}",
    { request: schemas.updateApplicationPlanTaskRequestSchema, response: plan },
  ],
  ["delete /api/plan/tasks/{task_id}", { response: plan }],
  ["get /api/portfolios", { response: schemas.portfolioDashboardSchema }],
  ["post /api/portfolios", { request: schemas.createPortfolioRequestSchema, response: mutation }],
  [
    "post /api/portfolios/add-school",
    { request: schemas.addSchoolToPortfolioRequestSchema, response: mutation },
  ],
  ["get /api/portfolios/{portfolio_id}", { response: schemas.portfolioWorkspaceSchema }],
  [
    "patch /api/portfolios/{portfolio_id}",
    { request: schemas.renamePortfolioRequestSchema, response: mutation },
  ],
  ["delete /api/portfolios/{portfolio_id}", { response: mutation }],
  [
    "post /api/portfolios/{portfolio_id}/schools",
    { request: schemas.addPortfolioSchoolRequestSchema, response: mutation },
  ],
  ["delete /api/portfolios/{portfolio_id}/schools/{school_id}", { response: mutation }],
  [
    "post /api/portfolios/{portfolio_id}/steps",
    { request: schemas.createPortfolioStepRequestSchema, response: mutation },
  ],
  [
    "patch /api/portfolios/{portfolio_id}/steps/{step_id}",
    { request: schemas.updatePortfolioStepRequestSchema, response: mutation },
  ],
  ["delete /api/portfolios/{portfolio_id}/steps/{step_id}", { response: mutation }],
];

type JsonContent = { readonly content?: { readonly "application/json"?: { readonly schema: ApiSchema } } };
type Operation = {
  readonly requestBody?: JsonContent;
  readonly responses: Readonly<Record<string, JsonContent>>;
};

const paths = openapi.paths as unknown as Readonly<Record<string, Readonly<Record<string, Operation>>>>;
const components = openapi.components.schemas as unknown as Readonly<Record<string, ApiSchema>>;

const bodySchema = (content: JsonContent | undefined) =>
  content?.content?.["application/json"]?.schema ?? {};

describe("API contract", () => {
  it.each(ENDPOINTS)("%s matches the backend", (name, { request, response }) => {
    const [method = "", path = ""] = name.split(" ");
    const operation = paths[path]?.[method];
    if (!operation) {
      throw new Error(`The API has no ${name}`);
    }
    const success = operation.responses["200"] ?? operation.responses["201"];
    expect([
      ...(request
        ? compareWithApi("request", request, bodySchema(operation.requestBody), components)
        : []),
      ...(response ? compareWithApi("response", response, bodySchema(success), components) : []),
    ]).toEqual([]);
  });

  it("covers every path that the client calls", () => {
    const called = [...clientSource.matchAll(/["`](\/api\/[^"`?]*)/g)].map(([, path = ""]) =>
      path.replace(/\$\{suffix\}$/, "").replace(/\$\{[^}]*\}/g, "{}"),
    );
    const covered = new Set(
      ENDPOINTS.map(([name]) => (name.split(" ")[1] ?? "").replace(/\{\w+\}/g, "{}")),
    );
    expect(called.length).toBeGreaterThan(20);
    expect([...new Set(called)].filter((path) => !covered.has(path))).toEqual([]);
  });
});

describe("compareWithApi", () => {
  const compare = (direction: "request" | "response", web: z.ZodTypeAny, api: ApiSchema) =>
    compareWithApi(direction, z.object({ x: web }), { type: "object", properties: { x: api } }, {});

  it("finds what would fail in production", () => {
    expect(compare("request", z.string(), { type: "string", maxLength: 80 })).toHaveLength(1);
    expect(compare("request", z.string().max(80), { type: "string", maxLength: 80 })).toEqual([]);
    expect(compare("response", z.enum(["a"]), { type: "string", enum: ["a", "b"] })).toHaveLength(1);
    expect(compare("request", z.enum(["a"]), { type: "string", enum: ["a", "b"] })).toEqual([]);
    expect(
      compare("response", z.string(), { anyOf: [{ type: "string" }, { type: "null" }] }),
    ).toHaveLength(1);
    expect(compare("response", z.number(), { type: "string" })).toHaveLength(1);
  });
});
