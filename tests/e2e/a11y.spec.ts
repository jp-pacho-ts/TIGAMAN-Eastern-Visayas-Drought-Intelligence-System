import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./support/helpers";

const PUBLIC = ["/dashboard", "/monitoring", "/predictions", "/analytics", "/evaluation", "/methodology", "/reports", "/login"];
const ADMIN = ["/admin", "/admin/datasets", "/admin/predictions", "/admin/models", "/admin/activity"];

async function scan(page: Page, path: string) {
  await page.goto(path);
  await page.waitForLoadState("networkidle");
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  const summary = violations.map((v) => `${v.impact} ${v.id} (${v.nodes.length})`);
  console.log(`axe ${path}: ${summary.length ? summary.join(", ") : "no violations"}`);
  const bad = violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(bad.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`)).toEqual([]);
}

for (const path of PUBLIC) test(`axe: ${path}`, async ({ page }) => scan(page, path));

for (const path of ADMIN) {
  test(`axe: ${path}`, async ({ page }) => {
    await signIn(page, undefined, path);
    await scan(page, path);
  });
}
