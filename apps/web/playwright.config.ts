import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

// Tests the production build against the real API with an empty SQLite database. Run `pnpm build` first.
const database = path.join(mkdtempSync(path.join(tmpdir(), "opencollege-e2e-")), "test.db");

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://localhost:3000",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"] }, grep: /@phone/ },
  ],
  webServer: [
    {
      command: `${process.env.PYTHON ?? "python3"} -m uvicorn src.main:app --port 8000`,
      cwd: path.resolve(__dirname, "../api"),
      url: "http://localhost:8000/health",
      env: {
        DATABASE_URL: `sqlite+aiosqlite:///${database}`,
        JWT_SECRET: "browser-tests-only-0123456789abcdef",
        RESEND_API_KEY: "browser-tests-only",
        // Every test signs up from the same address.
        EMAIL_VISITOR_HOURLY_LIMIT: "0",
        EMAIL_VISITOR_DAILY_LIMIT: "0",
        RESEND_BASE_URL: "http://localhost:8025",
        EMAIL_FROM: "OpenCollege <test@example.com>",
      },
    },
    { command: "node e2e/fake-resend.mjs", url: "http://localhost:8025" },
    { command: "pnpm start", url: "http://localhost:3000" },
  ],
});
