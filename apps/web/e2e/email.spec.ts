import { randomUUID } from "node:crypto";
import { expect, test, type APIRequestContext } from "@playwright/test";
import { accountMenu, register, signIn, signOut } from "./helpers";

/** Waits for the newest email to `to` whose subject contains `subject`, and returns its code. */
async function codeFor(request: APIRequestContext, to: string, subject: string): Promise<string> {
  let code = "";
  await expect(async () => {
    const response = await request.get("http://localhost:8025/last", { params: { to } });
    const email = response.ok() ? await response.json() : {};
    expect(email.subject).toContain(subject);
    code = /\b\d{8}\b/.exec(email.text)?.[0] ?? "";
    expect(code).not.toBe("");
  }).toPass({ timeout: 10_000 });
  return code;
}

test("a new student confirms their email with a code @phone", async ({ page, request }) => {
  const email = `${randomUUID()}@example.com`;
  await page.goto("/auth");
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Need an account? Create one" }).click();
  await dialog.getByLabel("Email").fill(email);
  await dialog.getByLabel("Password").fill("password123");
  await dialog.getByRole("button", { name: "Create account", exact: true }).click();

  await expect(dialog).toContainText(`we sent to ${email}`);
  await expect(dialog.getByLabel("8-digit code")).toBeFocused();
  await dialog.getByRole("button", { name: "Do this later" }).click();
  await accountMenu(page).click();
  await page.getByRole("button", { name: "Confirm your email" }).click();

  const code = await codeFor(request, email, "confirmation code");
  await dialog.getByLabel("8-digit code").fill(code === "00000000" ? "11111111" : "00000000");
  await dialog.getByRole("button", { name: "Confirm email" }).click();
  await expect(dialog.getByRole("alert")).toContainText("wrong or has expired");
  await dialog.getByLabel("8-digit code").fill(`${code.slice(0, 4)} ${code.slice(4)}`);
  await dialog.getByRole("button", { name: "Confirm email" }).click();
  await expect(dialog).toBeHidden();
  await accountMenu(page).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirm your email" })).toBeHidden();
});

test("a student who forgot their password sets a new one", async ({ page, request }) => {
  const { email } = await register(request);
  await page.goto("/auth");
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Forgot your password?" }).click();
  await dialog.getByLabel("Email").fill(email);
  await dialog.getByRole("button", { name: "Send code" }).click();
  await expect(dialog.getByLabel("8-digit code")).toBeFocused();
  await dialog.getByLabel("8-digit code").fill(await codeFor(request, email, "password reset code"));
  await dialog.getByLabel("New password").fill("a-new-password");
  await dialog.getByRole("button", { name: "Save password and sign in" }).click();
  await expect(dialog).toBeHidden();

  // The /auth page opens the dialog by itself once signed out.
  await page.goto("/pricing");
  await signOut(page);
  await signIn(page, email, "a-new-password");
  await expect(accountMenu(page)).toBeVisible();
});
