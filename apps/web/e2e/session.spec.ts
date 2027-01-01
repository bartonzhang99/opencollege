import { expect, test } from "@playwright/test";
import { accountMenu, register, signIn, signOut, useSession } from "./helpers";

test("an outage while renewing keeps the student signed in", async ({ page, context, request }) => {
  await useSession(context, { ...(await register(request)), access_token: "expired" });
  let down = true;
  await page.route("**/api/auth/refresh", (route) =>
    down ? route.fulfill({ status: 503, json: {} }) : route.continue(),
  );
  await page.goto("/pricing");
  await expect(page.getByText("Reconnecting…")).toBeVisible();
  down = false;
  await expect(accountMenu(page)).toBeVisible();
});

test("two tabs that renew together both stay signed in", async ({ page, context, request }) => {
  await useSession(context, { ...(await register(request)), access_token: "expired" });
  const other = await context.newPage();
  await context.route("**/api/auth/refresh", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 300));
    await route.continue();
  });
  await Promise.all([page.goto("/pricing"), other.goto("/pricing")]);
  await expect(accountMenu(page)).toBeVisible();
  await expect(accountMenu(other)).toBeVisible();
});

test("a save after the sign-in expires still works", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  await page.goto("/transfer");
  const courses = page.locator("section", { hasText: "Articulated major preparation" }).getByRole("button");
  const saved = () =>
    page.waitForResponse((response) => response.url().endsWith("/progress") && response.ok());
  await Promise.all([saved(), courses.nth(0).click()]);
  await page.evaluate(() => localStorage.setItem("opencollege.access_token", "expired"));
  await Promise.all([saved(), courses.nth(1).click()]);
  await expect(courses.nth(1)).toContainText("In progress");
});

test("a session the server ended is explained", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  await page.goto("/transfer");
  const courses = page.locator("section", { hasText: "Articulated major preparation" }).getByRole("button");
  await expect(courses.first()).toBeVisible();
  await page.evaluate(() => {
    localStorage.setItem("opencollege.access_token", "expired");
    localStorage.setItem("opencollege.refresh_token", "revoked");
  });
  await courses.first().click();
  await expect(page.getByRole("alert").filter({ hasText: "You were signed out" })).toBeVisible();
});

test("signing back in shows the account's own plan", async ({ page, context, request }) => {
  const session = await register(request);
  await useSession(context, session);
  await page.goto("/plan");
  await page.locator('main a[href^="/plan/"]').first().click();
  await page.getByRole("button", { name: "Rename" }).click();
  await page.getByRole("dialog").getByLabel("Portfolio name").fill("My own plan");
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { name: "My own plan" })).toBeVisible();

  await page.goto("/plan");
  await signOut(page);
  // Signed out, the page creates starter portfolios for this device.
  await expect(page.getByRole("heading", { name: "UC CS Transfer" })).toBeVisible();
  await signIn(page, session.email);
  await expect(page.getByRole("heading", { name: "My own plan" })).toBeVisible();
});

test("an answer that arrives after signing out is dropped", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  let release = () => {};
  const signedOut = new Promise<void>((resolve) => (release = resolve));
  let late = "";
  await page.route("**/api/portfolios*", async (route) => {
    if (late) {
      return route.fulfill({ status: 503, json: {} });
    }
    const response = await route.fetch();
    late = (await response.json()).profile_id;
    await signedOut;
    return route.fulfill({ response });
  });
  await page.goto("/plan");
  await expect.poll(() => late).not.toBe("");
  await signOut(page);
  await expect(page.getByRole("main").getByRole("alert")).toBeVisible();
  const answered = page.waitForResponse((response) => response.ok());
  release();
  await (await answered).finished();
  await page.waitForTimeout(200);
  expect(await page.evaluate(() => localStorage.getItem("opencollege.profile_id"))).not.toBe(late);
});

test("a save that finishes after signing out is dropped", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  await page.goto("/plan");
  await expect(page.getByRole("button", { name: "New portfolio" })).toBeVisible();
  const profileId = () => page.evaluate(() => localStorage.getItem("opencollege.profile_id"));
  const accountProfileId = await profileId();
  expect(accountProfileId).not.toBeNull();
  let release = () => {};
  const signedOut = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/portfolios/*/steps/*", async (route) => {
    const response = await route.fetch();
    await signedOut;
    await route.fulfill({ response });
  });
  const saving = page.waitForRequest((sent) => sent.method() === "PATCH");
  await page.getByRole("button", { name: /^(Start|Mark done)/ }).click();
  await saving;
  await signOut(page);
  // The visitor's own page has loaded, so nothing else will store an id after the late answer.
  await expect.poll(profileId).not.toBe(accountProfileId);
  await expect.poll(profileId).not.toBeNull();
  const answered = page.waitForResponse((response) => response.request().method() === "PATCH");
  release();
  await (await answered).finished();
  await page.waitForTimeout(200);
  expect(await profileId()).not.toBe(accountProfileId);
});

test("signing out during a transfer save clears the plan", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  await page.goto("/transfer");
  let release = () => {};
  let saves = 0;
  const signedOut = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/transfer-tracker/**", async (route) => {
    if (route.request().method() === "GET") {
      return route.continue();
    }
    saves += 1;
    const response = await route.fetch();
    await signedOut;
    return route.fulfill({ response });
  });
  const saving = page.waitForRequest((sent) => sent.postDataJSON()?.current_gpa === 3.5);
  await page.getByLabel("Current GPA").fill("3.5");
  await saving;
  // This edit waits for the first save, so it is still unsent when the student signs out.
  await page.getByLabel("Current GPA").fill("3.6");
  await signOut(page);
  await expect(page.getByLabel("Current GPA")).toHaveValue("0");
  release();
  await page.waitForTimeout(400);
  await expect(page.getByLabel("Current GPA")).toHaveValue("0");
  expect(saves).toBe(1);
});

test("signing out in one tab signs out the other", async ({ page, context, request }) => {
  await useSession(context, await register(request));
  const other = await context.newPage();
  await Promise.all([page.goto("/pricing"), other.goto("/pricing")]);
  await expect(accountMenu(page)).toBeVisible();
  await signOut(other);
  await expect(page.getByRole("banner").getByRole("button", { name: "Sign in" })).toBeVisible();
});

test("selecting text past the edge keeps the dialog open", async ({ page }) => {
  await page.goto("/auth");
  const email = page.getByRole("dialog").getByLabel("Email");
  await email.fill("student@example.com");
  const box = await email.boundingBox();
  if (!box) {
    throw new Error("The email field is not on screen");
  }
  await page.mouse.move(box.x + 60, box.y + 10);
  await page.mouse.down();
  await page.mouse.move(10, box.y + 10, { steps: 5 });
  await page.mouse.up();
  await expect(email).toHaveValue("student@example.com");
  await page.mouse.click(10, box.y + 10);
  await expect(email).toBeHidden();
});

test("the sign-in dialog closes on /auth and keeps keyboard focus inside", async ({ page }) => {
  await page.goto("/auth");
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByLabel("Email")).toBeFocused();
  for (let press = 0; press < 8; press += 1) {
    await page.keyboard.press("Tab");
    // After the last control, focus may move to the browser itself, but never to the page behind.
    const isBehind = await page.evaluate(
      () => document.activeElement !== document.body && !document.activeElement?.closest("dialog"),
    );
    expect(isBehind).toBe(false);
  }
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await page.getByRole("main").getByRole("button", { name: "Sign in" }).click();
  await expect(dialog).toBeVisible();
});
