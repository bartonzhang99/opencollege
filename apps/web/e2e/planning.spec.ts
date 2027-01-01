import { expect, test } from "@playwright/test";

test("quick transfer edits survive slow saves", async ({ page }) => {
  await page.goto("/transfer");
  const courses = page.locator("section", { hasText: "Articulated major preparation" }).getByRole("button");
  await expect(courses.first()).toBeVisible();
  await page.route("**/transfer-tracker/progress", async (route) => {
    const response = await route.fetch();
    await new Promise((resolve) => setTimeout(resolve, 300));
    await route.fulfill({ response });
  });
  const lastSave = page.waitForResponse(
    (response) =>
      response.url().endsWith("/progress") &&
      Object.keys(response.request().postDataJSON().course_statuses).length === 3,
  );
  for (const index of [0, 1, 2]) {
    await courses.nth(index).click();
  }
  await lastSave;
  await page.reload();
  for (const index of [0, 1, 2]) {
    await expect(courses.nth(index)).toContainText("In progress");
  }
});

test("a cleared number is saved as zero, and one out of range is corrected", async ({ page }) => {
  await page.goto("/transfer");
  const gpa = page.getByLabel("Current GPA");
  await gpa.pressSequentially("5");
  await expect(gpa).toHaveValue("4");
  await gpa.fill("");
  await expect(gpa).toHaveValue("");
  const saved = page.waitForResponse((response) => response.request().method() === "PUT" || response.request().method() === "POST");
  await gpa.blur();
  await expect(gpa).toHaveValue("0");
  expect((await saved).request().postDataJSON().current_gpa).toBe(0);
});

test("a failed college change shows an error", async ({ page }) => {
  await page.goto("/transfer");
  const college = page.getByLabel("Community college");
  await expect(college).toHaveValue("de-anza");
  await page.route("**/transfer-tracker/plan**", (route) => route.fulfill({ status: 500, json: {} }));
  await college.selectOption("smc");
  await expect(page.getByRole("main").getByRole("alert")).toBeVisible();
});

test("onboarding asks for real answers and saves them @phone", async ({ page }) => {
  await page.goto("/start");
  await page.getByRole("button", { name: /California community college/ }).click();
  const next = page.getByRole("button", { name: "Continue" });
  await next.click();
  await next.click();
  await expect(page.locator("[aria-invalid=true]")).toHaveCount(5);

  await page.getByLabel("Community college").selectOption("de-anza");
  await page.getByLabel("GPA", { exact: true }).fill("3.5");
  await page.getByLabel("Major GPA").fill("5");
  await page.getByLabel("UC-transferable units completed").fill("40");
  await page.getByLabel("Intended major").selectOption("economics");
  await next.click();
  await expect(page.getByLabel("Major GPA")).toHaveAccessibleDescription("Enter 4 or less.");
  await page.getByLabel("Major GPA").fill("3.6");
  await next.click();

  const save = page.waitForRequest((request) => request.url().endsWith("/api/profiles"));
  await page.getByRole("button", { name: "See my plan" }).click();
  expect((await save).postDataJSON()).toMatchObject({
    gpa: 3.5,
    majorGpa: 3.6,
    completedUnits: 40,
    completedCourseCodes: [],
    targetSchoolIds: [],
  });
  await expect(page).toHaveURL(/\/plan$/);
});

test("deleting a portfolio asks first @phone", async ({ page }) => {
  await page.goto("/plan");
  const portfolios = page.locator('main a[href^="/plan/"]');
  await expect(portfolios).toHaveCount(3);
  await portfolios.first().click();
  const remove = page.getByRole("main").getByRole("button", { name: "Delete portfolio" });
  await remove.click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toBeHidden();
  await remove.click();
  await dialog.getByRole("button", { name: "Delete portfolio" }).click();
  await expect(page).toHaveURL(/\/plan$/);
  await expect(portfolios).toHaveCount(2);
});

test("a failed rename shows its error in the dialog", async ({ page }) => {
  await page.goto("/plan");
  await page.locator('main a[href^="/plan/"]').first().click();
  await page.getByRole("button", { name: "Rename" }).click();
  await page.route("**/api/portfolios/*", (route) => route.fulfill({ status: 500, json: {} }));
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("dialog").getByRole("alert")).toBeVisible();
});

test("the school picker explains when its schools cannot load", async ({ page }) => {
  await page.goto("/plan");
  const portfolio = page.locator('main a[href^="/plan/"]').first();
  const path = (await portfolio.getAttribute("href")) ?? "";
  let down = true;
  await page.route("**/api/portfolios?*", (route) =>
    down ? route.fulfill({ status: 503, json: {} }) : route.continue(),
  );
  await page.goto(path);
  await page.getByRole("button", { name: "Add a school" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("alert")).toBeVisible();
  down = false;
  await dialog.getByRole("button", { name: "Try again" }).click();
  await expect(dialog.getByRole("option", { name: "UC Irvine" })).toBeAttached();
});

test("adding a step keeps the draft and shows the new step", async ({ page }) => {
  await page.goto("/plan");
  await page.locator('main a[href^="/plan/"]').first().click();
  const add = page.getByRole("main").getByRole("button", { name: "Add a step" });
  await add.click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Step title").fill("Email the transfer center");
  await dialog.getByRole("button", { name: "Close" }).click();
  await add.click();
  await expect(dialog.getByLabel("Step title")).toHaveValue("Email the transfer center");
  await dialog.getByRole("button", { name: "Add", exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect(page.getByRole("heading", { name: "Email the transfer center" })).toBeVisible();
});
