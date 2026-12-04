import { readFileSync } from "node:fs";
import { resolve } from "node:path";

export const ROOT = resolve(__dirname, "../../..");
export const API_DIR = resolve(ROOT, "services/api");
export const API_PORT = 8100;
export const WEB_PORT = 3100;

/** Process env with DATABASE_URL pointed at TEST_DATABASE_URL. Refuses anything but the test DB. */
export function testDbEnv(): NodeJS.ProcessEnv {
  const text = readFileSync(resolve(ROOT, ".env"), "utf8");
  const line = text.split(/\r?\n/).find((l) => l.startsWith("TEST_DATABASE_URL="));
  const url = line?.slice("TEST_DATABASE_URL=".length).trim().replace(/^"|"$/g, "");
  if (!url || !/\/tigaman_test(\?|$)/.test(url)) throw new Error("TEST_DATABASE_URL must point at tigaman_test");
  // E2E covers the demonstration flow; the dev .env may select the trained models.
  return { ...process.env, DATABASE_URL: url, CORS_ORIGINS: `http://localhost:${WEB_PORT}`, PREDICTION_PROVIDER: "mock" };
}

export const ADMIN = { email: "e2e.admin@test.local", password: "e2e-admin-password-1" };
export const VIEWER = { email: "e2e.viewer@test.local", password: "e2e-viewer-password-1" };
