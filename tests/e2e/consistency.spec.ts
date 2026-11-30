import { expect, test } from "@playwright/test";
import { API } from "./support/helpers";

// Same province and month on every surface: dashboard, monitoring, analytics, CSV export, report print view.
const P = "PH-LEY";
const M = "2025-11";
const fmtSigned = (n: number) => (n < 0 ? `−${Math.abs(n).toFixed(2)}` : n.toFixed(2));

test("Leyte, November 2025 agrees on every page and in the export", async ({ page, request, isMobile }) => {
  const api = await (await request.get(`${API}/climate?province=${P}&from=${M}&to=${M}`)).json();
  const r = api.data[0];
  const dash = await (await request.get(`${API}/dashboard?province=${P}&month=${M}`)).json();
  expect(dash.data.climate.find((c: { province: string }) => c.province === P)).toEqual(r);
  const spi = fmtSigned(r.spi3);
  const label = r.drought_label as string;

  await page.goto(`/dashboard?province=${P}&month=${M}`);
  const dashRow = page.getByRole("article").filter({ has: page.locator("#top-story") });
  await expect(dashRow).toContainText("Leyte");
  await expect(dashRow).toContainText(spi);
  await expect(dashRow).toContainText(String(Math.round(r.rainfall_mm)));
  await expect(dashRow).toContainText(label);

  await page.goto(`/monitoring?province=${P}&month=${M}`);
  const monRow = page.getByRole("row", { name: /Leyte/ }).first();
  await expect(monRow).toContainText(spi);
  await expect(monRow).toContainText(label);
  if (!isMobile) await expect(page.getByText(`${Math.round(r.rainfall_mm)} mm`).first()).toBeVisible();

  await page.goto(`/analytics?province=${P}&from=${M}&to=${M}`);
  const anRow = page.getByRole("table", { name: /Climate records/ }).getByRole("row").nth(1);
  await expect(anRow).toContainText(spi);
  await expect(anRow).toContainText(r.rainfall_mm.toFixed(1));

  const csv = await (await request.get(`${API}/reports/export?type=climate&province=${P}&from=${M}&to=${M}&format=csv`)).text();
  const line = csv.split("\n").find((l) => l.includes(`,${P},${M},`))!;
  expect(line).toContain(`,${r.rainfall_mm},${r.spi3},${r.drought_class},${label},`);

  await page.goto(`/reports?month=${M}`);
  await page.emulateMedia({ media: "print" });
  const printRow = page.getByRole("row", { name: /Leyte/ }).first();
  await expect(printRow).toContainText(spi);
  await expect(printRow).toContainText(label);
  await expect(page.getByText("Demonstration data: these figures are synthetic")).toBeVisible();
});
