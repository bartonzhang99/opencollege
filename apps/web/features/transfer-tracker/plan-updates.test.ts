import type { TransferTrackerPlanDto } from "@opencollege/api-client";
import { describe, expect, it } from "vitest";
import { cycleCalGetcArea, keepProgress } from "./plan-updates";

const plan = {
  cc_id: "de-anza",
  english_completed_count: 1,
  math_completed: false,
  cal_getc: [{ id: "1A", status: "completed", counts_toward_eleven: true }],
  cal_getc_statuses: { "1A": { status: "completed" } },
  metrics: { cal_getc_completed: 1 },
} as unknown as TransferTrackerPlanDto;

describe("keepProgress", () => {
  it("keeps English progress in step with an edit the loaded plan has not seen", () => {
    const edited = cycleCalGetcArea(plan, "1A");
    const merged = keepProgress({ ...plan, cc_id: "smc" }, edited);
    expect(merged.cc_id).toBe("smc");
    expect(merged.cal_getc_statuses["1A"]?.status).toBe("not_started");
    expect(merged.english_completed_count).toBe(0);
  });
});
