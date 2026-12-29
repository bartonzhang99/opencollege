import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

for (const [path, endpoint] of [
  ["/pricing", "pricing"],
  ["/knowledge", "kb/status"],
  ["/explore/uc-berkeley", "institutions/uc-berkeley"],
] as const) {
  test(`${path} offers a retry after an outage`, async ({ page }) => {
    let down = true;
    await page.route(`**/api/${endpoint}`, (route) =>
      down ? route.fulfill({ status: 503, json: {} }) : route.continue(),
    );
    await page.goto(path);
    const alert = page.getByRole("main").getByRole("alert");
    await expect(alert).toBeVisible();
    down = false;
    await alert.getByRole("button", { name: "Try again" }).click();
    await expect(alert).toBeHidden();
  });
}

test("typing a search sends one request", async ({ page }) => {
  const searches: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.searchParams.has("q")) {
      searches.push(url.searchParams.get("q") ?? "");
    }
  });
  await page.goto("/explore");
  await expect(page.getByRole("heading", { name: /Berkeley/ })).toBeVisible();
  await page.getByPlaceholder("Search").pressSequentially("davis", { delay: 30 });
  await expect(page.getByRole("heading", { name: /Berkeley/ })).toBeHidden();
  await expect(page.getByRole("heading", { name: /Davis/ })).toBeVisible();
  expect(searches).toEqual(["davis"]);
});

test("an unknown school is reported as not found", async ({ page }) => {
  await page.goto("/explore/no-such-school");
  await expect(page.getByText("Campus not found.")).toBeVisible();
});

test("school pathways are readable in Chinese", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("opencollege.locale", "zh-Hans"));
  await page.goto("/explore/uc-berkeley");
  await expect(page.getByText("德安扎学院 → 加州大学伯克利分校")).not.toHaveCount(0);
  await expect(page.getByRole("main")).not.toContainText(/\d units|de-anza/);
});

for (const path of ["/", "/explore", "/start", "/plan", "/transfer", "/counselor", "/pricing", "/knowledge"]) {
  test(`${path} has no serious accessibility problems`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(path, { waitUntil: "networkidle" });
    const { violations } = await new AxeBuilder({ page }).analyze();
    const serious = violations.filter(({ impact }) => impact === "serious" || impact === "critical");
    expect(serious.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
  });
}
