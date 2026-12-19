import { describe, expect, it } from "vitest";
import { gradePointsFor, meetsGpaFloor, remainingUnits, weightedGpa } from "./gpa";
import { parseStudentProfile } from "./validators";

describe("weightedGpa", () => {
  it("returns the unit-weighted average", () => {
    const gpa = weightedGpa([
      { units: 4, gradePoints: 4 },
      { units: 3, gradePoints: 3 },
    ]);
    expect(gpa).toBe(3.57);
  });

  it("returns null when no units are present", () => {
    expect(weightedGpa([])).toBeNull();
  });
});

describe("gradePointsFor", () => {
  it("maps letter grades and rejects unknown letters", () => {
    expect(gradePointsFor("A-")).toBe(3.7);
    expect(gradePointsFor("Z")).toBeNull();
  });
});

describe("meetsGpaFloor", () => {
  it("treats the floor as inclusive", () => {
    expect(meetsGpaFloor(3.4, 3.4)).toBe(true);
    expect(meetsGpaFloor(3.39, 3.4)).toBe(false);
  });
});

describe("remainingUnits", () => {
  it("never returns a negative remainder", () => {
    expect(remainingUnits(70, 60)).toBe(0);
    expect(remainingUnits(42, 60)).toBe(18);
  });
});

describe("parseStudentProfile", () => {
  it("accepts a complete undergraduate profile", () => {
    const profile = parseStudentProfile({
      track: "undergrad",
      currentGrade: 11,
      gpa: 3.86,
      intendedMajor: "computer-science",
      english: { kind: "toefl", score: 108 },
      annualBudgetUsd: 70000,
      targetSchoolIds: ["uc-berkeley"],
    });
    expect(profile.track).toBe("undergrad");
  });

  it("rejects a transfer profile missing a college", () => {
    expect(() =>
      parseStudentProfile({
        track: "cc_transfer",
        gpa: 3.7,
        majorGpa: 3.8,
        completedUnits: 40,
        completedCourseCodes: [],
        intendedMajor: "economics",
        targetSchoolIds: ["ucla"],
      }),
    ).toThrow();
  });
});
