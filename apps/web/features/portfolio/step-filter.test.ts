import { describe, expect, it } from "vitest";
import { ALL_STEPS, filterSteps } from "./step-filter";

const shared = { scope: "shared", stage: "materials", status: "done" } as const;
const school = { scope: "school", stage: "specifics", status: "todo" } as const;
const submission = { scope: "submission", stage: "submit", status: "todo" } as const;
const sharedSubmit = { scope: "shared", stage: "submit", status: "in_progress" } as const;
const steps = [shared, school, submission, sharedSubmit];

describe("filterSteps", () => {
  it("shows every step without a filter", () => {
    expect(filterSteps(steps, ALL_STEPS)).toEqual(steps);
  });

  it("counts any step in the submit stage as a submission step", () => {
    expect(filterSteps(steps, { ...ALL_STEPS, scope: "submission" })).toEqual([submission, sharedSubmit]);
  });

  it("applies the scope, the stage and hiding done steps together", () => {
    expect(filterSteps(steps, { ...ALL_STEPS, scope: "shared", hideDone: true })).toEqual([sharedSubmit]);
    expect(filterSteps(steps, { ...ALL_STEPS, scope: "shared", stage: "materials" })).toEqual([shared]);
  });
});
