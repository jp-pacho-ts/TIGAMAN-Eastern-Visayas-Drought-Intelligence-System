import { expect, test } from "@playwright/test";
import { waitForServiceWorker } from "./support/helpers";

test("offline reload shows saved data with the stale banner", async ({ page, context }) => {
  await page.goto("/dashboard?month=2025-11");
  await waitForServiceWorker(page);
  await page.goto("/dashboard?month=2025-11");
  await expect(page.getByRole("heading", { name: "Drought bulletin", exact: true })).toBeVisible();
  await context.setOffline(true);
  await page.reload();
  await expect(page.getByRole("status").filter({ hasText: /Offline — showing data saved .*; may be out of date/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Drought bulletin", exact: true })).toBeVisible();
  await context.setOffline(false);
});

test("/admin is not served offline and never cached", async ({ page, context }) => {
  await page.goto("/dashboard");
  await waitForServiceWorker(page);
  await context.setOffline(true);
  await page.goto("/admin").catch(() => {});
  await expect(page.getByRole("heading", { name: "You are offline" })).toBeVisible();
  await context.setOffline(false);
  const cached = await page.evaluate(async () => {
    const urls: string[] = [];
    for (const name of await caches.keys()) for (const req of await (await caches.open(name)).keys()) urls.push(new URL(req.url).pathname);
    return urls;
  });
  expect(cached.filter((u) => /^\/admin(\/|$)|^\/api\/v1\/(admin|auth)\//.test(u))).toEqual([]);
});
