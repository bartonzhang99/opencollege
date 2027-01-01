import { randomUUID } from "node:crypto";
import type { APIRequestContext, BrowserContext, Page } from "@playwright/test";

const PASSWORD = "password123";

type Session = {
  readonly email: string;
  readonly access_token: string;
  readonly refresh_token: string;
};

export async function register(request: APIRequestContext): Promise<Session> {
  const email = `${randomUUID()}@example.com`;
  const response = await request.post("/backend/api/auth/register", {
    data: { email, password: PASSWORD },
  });
  return { ...(await response.json()), email };
}

/** Signs every page of the context in, once, before the app starts. */
export async function useSession(context: BrowserContext, session: Session): Promise<void> {
  await context.addInitScript(({ access_token, refresh_token }) => {
    if (!localStorage.getItem("e2e.seeded")) {
      localStorage.setItem("e2e.seeded", "1");
      localStorage.setItem("opencollege.access_token", access_token);
      localStorage.setItem("opencollege.refresh_token", refresh_token);
    }
  }, session);
}

export const accountMenu = (page: Page) =>
  page.getByRole("banner").getByRole("button", { expanded: false });

export async function signIn(page: Page, email: string, password = PASSWORD): Promise<void> {
  await page.getByRole("banner").getByRole("button", { name: "Sign in" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Email").fill(email);
  await dialog.getByLabel("Password").fill(password);
  await dialog.getByRole("button", { name: "Sign in", exact: true }).click();
  await dialog.waitFor({ state: "detached" });
}

export async function signOut(page: Page): Promise<void> {
  await accountMenu(page).click();
  await page.getByRole("button", { name: "Sign out" }).click();
}
