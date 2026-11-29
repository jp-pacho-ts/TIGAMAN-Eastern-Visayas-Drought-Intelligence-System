import { defineConfig, devices } from "@playwright/test";
import { API_DIR, API_PORT, ROOT, WEB_PORT, testDbEnv } from "./support/env";

// Own ports, so an API on the main DB at :8000 is never reused by mistake.
export default defineConfig({
  testDir: ".",
  testMatch: "*.spec.ts",
  globalSetup: "./global-setup.ts",
  globalTeardown: "./global-teardown.ts",
  // One worker: admin specs write to the shared test DB.
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 45_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["html", { outputFolder: `${ROOT}/playwright-report`, open: "never" }]],
  outputDir: `${ROOT}/test-results`,
  use: { baseURL: `http://localhost:${WEB_PORT}`, trace: "retain-on-failure", screenshot: "only-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      // env below carries DATABASE_URL = TEST_DATABASE_URL.
      command: `uv run python -m uvicorn app.main:app --port ${API_PORT}`,
      cwd: API_DIR,
      url: `http://localhost:${API_PORT}/api/v1/health`,
      env: testDbEnv() as Record<string, string>,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `pnpm --filter web build && pnpm --filter web start -p ${WEB_PORT}`,
      cwd: ROOT,
      url: `http://localhost:${WEB_PORT}/dashboard`,
      env: { API_BASE_URL: `http://localhost:${API_PORT}` },
      reuseExistingServer: false,
      timeout: 600_000,
    },
  ],
});
