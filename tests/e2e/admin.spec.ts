import { expect, test } from "@playwright/test";
import { VIEWER } from "./support/env";
import { API, pick, signIn } from "./support/helpers";

test.describe.configure({ mode: "serial" });
test.beforeEach(({ isMobile }) => test.skip(isMobile, "admin flows write to the test DB once, on desktop"));

const HEADER = "province_code,observation_month,rainfall_mm,spi3,data_source";
const VALID = `${HEADER}\nPH-LEY,2026-01,120.5,-1.20,e2e fixture\nPH-BIL,2026-01,,,e2e fixture\n`;
const INVALID = `${HEADER}\nPH-XXX,2026-01,10,0.1,e2e\nPH-LEY,2026-13,abc,9,e2e\n`;

test("admin API routes are protected without a session", async ({ request }) => {
  for (const path of ["/admin/datasets", "/admin/predictions", "/admin/activity"]) {
    expect((await request.get(`${API}${path}`)).status()).toBe(401);
  }
  const gen = await request.post(`${API}/admin/predictions/generate`, { data: { province: "PH-LEY", observation_month: "2025-11" } });
  expect(gen.status()).toBe(401);
});

test("signed-out /admin redirects to login, and login returns to next", async ({ page }) => {
  await page.goto("/admin/datasets");
  await expect(page).toHaveURL(/\/login\?next=%2Fadmin%2Fdatasets/);
  await page.getByLabel("Email").fill("e2e.admin@test.local");
  await page.getByLabel("Password").fill("wrong-password-xx");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Email or password is incorrect.")).toBeVisible();
  await signIn(page, undefined, "/admin/datasets");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});

test("CSV import: invalid file is rejected per row and nothing is stored", async ({ page, request }) => {
  await signIn(page, undefined, "/admin/datasets");
  await page.locator("input[type=file]").setInputFiles({ name: "bad.csv", mimeType: "text/csv", buffer: Buffer.from(INVALID) });
  await page.getByRole("button", { name: "Check rows" }).click();
  await expect(page.getByText("Rejected rows")).toBeVisible();
  await expect(page.getByText("No rows passed the checks")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Import/ })).toHaveCount(0);
  const stored = await (await request.get(`${API}/climate?from=2026-01&to=2026-01`)).json();
  expect(stored.meta.total).toBe(0);
});

test("CSV import: valid file validates, imports and is served by the API", async ({ page, request }) => {
  await signIn(page, undefined, "/admin/datasets");
  await page.locator("input[type=file]").setInputFiles({ name: "good.csv", mimeType: "text/csv", buffer: Buffer.from(VALID) });
  await page.getByRole("button", { name: "Check rows" }).click();
  await page.getByRole("button", { name: "Import 2 rows" }).click();
  await expect(page.getByText(/Imported/).first()).toBeVisible();
  await expect.poll(async () => (await (await request.get(`${API}/climate?from=2026-01&to=2026-01`)).json()).meta.total).toBe(2);
  const stored = await (await request.get(`${API}/climate?from=2026-01&to=2026-01`)).json();
  const ley = stored.data.find((r: { province: string }) => r.province === "PH-LEY");
  expect(ley).toMatchObject({ rainfall_mm: 120.5, spi3: -1.2, drought_class: 1, is_synthetic: false });
  const bil = stored.data.find((r: { province: string }) => r.province === "PH-BIL");
  expect(bil).toMatchObject({ spi3: null, drought_class: null }); // missing is never class 0
});

test("admin generates and stores a demonstration prediction", async ({ page, request }) => {
  await signIn(page, undefined, "/admin/predictions");
  const main = page.getByRole("main");
  await main.getByRole("combobox", { name: "Province" }).click();
  await page.getByRole("option", { name: "Leyte", exact: true }).click();
  await pick(page, "Observation month", "Jan 2026");
  await page.getByRole("button", { name: "Generate and save outlook" }).click();
  await expect(page.getByRole("heading", { name: "Experimental outlook for February 2026" })).toBeVisible();
  await expect(page.getByText("Decision Tree class")).toBeVisible();
  const hist = await (await request.get(`${API}/predictions/history?province=PH-LEY&from=2026-02&to=2026-02`)).json();
  expect(hist.data.length).toBeGreaterThanOrEqual(1);
  const p = hist.data[0];
  expect(p.models_agree).toBe(p.decision_tree.class === p.knn.derived_class);
  await expect(page.getByRole("table").last()).toContainText("Leyte");
});

test("logout ends the admin session", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("link", { name: "Sign in" }).first()).toBeVisible();
  await page.goto("/admin");
  await expect(page).toHaveURL(/\/login/);
  expect((await page.request.get("/api/v1/auth/me")).status()).toBe(401);
});

test("non-admin sees the 403 state and the API refuses", async ({ page }) => {
  await signIn(page, VIEWER, "/admin");
  await expect(page.getByText("You are signed in, but not as an administrator")).toBeVisible();
  expect((await page.request.get("/api/v1/admin/datasets")).status()).toBe(403);
});

test("admin console has its own shell, not the public navigation", async ({ page }) => {
  await signIn(page, undefined, "/admin");
  await expect(page.getByRole("navigation", { name: "Admin" }).filter({ visible: true })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Back to public site" }).filter({ visible: true }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: /^Notifications/ })).toBeVisible();
});
