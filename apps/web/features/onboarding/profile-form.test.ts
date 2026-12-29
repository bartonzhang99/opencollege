import { describe, expect, it } from "vitest";
import { EMPTY_PROFILE_FORM, readProfileForm, type ProfileForm } from "./profile-form";

const transfer: ProfileForm = {
  ...EMPTY_PROFILE_FORM,
  gpa: "3.5",
  majorGpa: "3.6",
  units: "45",
  collegeId: "de-anza",
  major: "economics",
};
const undergrad: ProfileForm = {
  ...EMPTY_PROFILE_FORM,
  grade: "11",
  gpa: "3.8",
  major: "economics",
  englishKind: "ielts",
  score: "7.5",
  budget: "70000",
};

describe("readProfileForm", () => {
  it("asks for every blank answer instead of saving 0 or a sample", () => {
    const { profile, problems } = readProfileForm("cc_transfer", EMPTY_PROFILE_FORM);
    expect(profile).toBeNull();
    expect(problems).toEqual({
      collegeId: { kind: "required" },
      gpa: { kind: "required" },
      majorGpa: { kind: "required" },
      units: { kind: "required" },
      major: { kind: "required" },
    });
    expect(Object.keys(readProfileForm("undergrad", EMPTY_PROFILE_FORM).problems ?? {}).sort()).toEqual(
      ["budget", "englishKind", "gpa", "grade", "major"],
    );
  });

  it("marks the exact field and limit", () => {
    expect(readProfileForm("undergrad", { ...undergrad, score: "105" }).problems).toEqual({
      score: { kind: "tooHigh", limit: 9 },
    });
    expect(readProfileForm("cc_transfer", { ...transfer, gpa: "-1", units: "many" }).problems).toEqual({
      gpa: { kind: "tooLow", limit: 0 },
      units: { kind: "notNumber" },
    });
    expect(readProfileForm("undergrad", { ...undergrad, score: "" }).problems).toEqual({
      score: { kind: "required" },
    });
  });

  it("accepts complete answers, including a real 0", () => {
    expect(readProfileForm("cc_transfer", { ...transfer, units: "0", courses: " MATH 1A, " }).profile)
      .toMatchObject({ completedUnits: 0, completedCourseCodes: ["MATH 1A"], targetSchoolIds: [] });
    expect(readProfileForm("undergrad", undergrad).profile).toMatchObject({
      english: { kind: "ielts", score: 7.5 },
    });
  });
});
