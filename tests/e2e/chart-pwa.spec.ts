import { expect, test } from "@playwright/test";
import { API } from "./support/helpers";

// Acceptance #7: the SPI-3 chart plots the API's values (read back through the hover tooltip).
test("analytics SPI-3 chart plots the API values", async ({ page, request, isMobile }) => {
  test.skip(isMobile, "hover tooltip is a desktop interaction");
  const P = "PH-LEY";
  const from = "2025-01";
  const to = "2025-11";
  const api = await (await request.get(`${API}/climate?province=${P}&from=${from}&to=${to}`)).json();
  const rows = api.data as { observation_month: string; spi3: number | null }[];
  expect(rows.length).toBeGreaterThan(2);

  await page.goto(`/analytics?province=${P}&from=${from}&to=${to}`);
  // Recharts exposes the chart as role=application named by its title.
  const plot = page.getByRole("application", { name: "SPI-3 with drought thresholds" }).locator(".recharts-cartesian-grid").first();
  const box = (await plot.boundingBox())!;
  // Points are evenly spaced across the plot; hover each and compare the tooltip.
  for (const [i, r] of rows.entries()) {
    const x = box.x + (box.width * i) / (rows.length - 1);
    await page.mouse.move(Math.min(Math.max(x, box.x + 1), box.x + box.width - 1), box.y + box.height / 2);
    const tip = page.locator(".tig-tooltip").filter({ visible: true }).first();
    // Same format as signed(v, 1) in lib/format.ts.
    const want = r.spi3 == null ? "No data" : `${r.spi3 < 0 ? "−" : ""}${Math.abs(r.spi3).toFixed(1)}`;
    await expect(tip).toContainText(want);
  }
});

// Acceptance #18 (partial): installability prerequisites. Lighthouse and a real install prompt stay manual.
test("PWA manifest, icons and service worker meet install criteria", async ({ page, request }) => {
  const res = await request.get("/manifest.webmanifest");
  expect(res.ok()).toBeTruthy();
  const m = await res.json();
  expect(m.name).toBeTruthy();
  expect(m.start_url).toBeTruthy();
  expect(["standalone", "fullscreen", "minimal-ui"]).toContain(m.display);
  const sizes = (m.icons as { sizes: string; src: string }[]).map((i) => i.sizes);
  expect(sizes).toContain("192x192");
  expect(sizes).toContain("512x512");
  for (const icon of m.icons) expect((await request.get(icon.src)).ok()).toBeTruthy();

  await page.goto("/dashboard");
  await expect(page.locator('link[rel="manifest"]')).toHaveCount(1);
  const active = await page.evaluate(async () => !!(await navigator.serviceWorker.ready).active);
  expect(active).toBe(true);
});
