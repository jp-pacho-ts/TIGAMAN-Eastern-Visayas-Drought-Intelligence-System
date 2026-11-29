import { expect, test } from "@playwright/test";
import { pick } from "./support/helpers";

const PAGES = [
  ["Dashboard", "/dashboard"],
  ["Monitoring", "/monitoring"],
  ["Predictions", "/predictions"],
  ["Analytics", "/analytics"],
  ["Evaluation", "/evaluation"],
  ["Methodology", "/methodology"],
  ["Reports", "/reports"],
] as const;

test("public navigation reaches every public page", async ({ page, isMobile }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/dashboard/);
  const nav = page.getByRole("navigation", { name: "Main" }).filter({ visible: true });
  for (const [label, path] of PAGES) {
    if (isMobile && ["Evaluation", "Methodology"].includes(label)) {
      await nav.getByRole("button", { name: "More" }).click();
      await page.getByRole("dialog").getByRole("link", { name: label }).click();
    } else if (["Evaluation", "Methodology"].includes(label)) {
      await nav.getByRole("button", { name: "About" }).click();
      await page.getByRole("dialog", { name: "About the system" }).getByRole("link", { name: label }).click();
    } else {
      await nav.getByRole("link", { name: label, exact: true }).click();
    }
    await expect(page).toHaveURL(new RegExp(path));
    await expect(page.getByRole("heading", { level: 1, name: label })).toBeAttached();
  }
});

test("dashboard: province and month change update map, bulletin and outlook", async ({ page }) => {
  await page.goto("/dashboard?month=2025-11");
  // All provinces: regional outlook is counts plus disagreements, never an average.
  const bulletin = page.locator("section[aria-labelledby=bulletin-title]");
  await expect(bulletin).toContainText("November 2025");
  await expect(bulletin.getByRole("heading", { name: "Next month across the region" })).toBeVisible();
  await expect(bulletin.getByRole("list", { name: "Provinces by expected drought level next month" })).toBeVisible();
  await expect(bulletin).toContainText(/Models disagree in \d of 6 provinces/);
  await expect(bulletin.getByRole("list", { name: "Other provinces" }).getByRole("article")).toHaveCount(6);

  await pick(page, "Province", "Leyte");
  await expect(page).toHaveURL(/province=PH-LEY/);
  await expect(page.locator("#top-story")).toContainText("Leyte");
  await expect(page.getByRole("button", { name: /^Leyte: / })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("Leyte monthly rainfall, last 12 months").first()).toBeAttached();

  await pick(page, "Month", "Oct 2025");
  await expect(page).toHaveURL(/month=2025-10/);
  await expect(bulletin).toContainText("October 2025");
  await expect(bulletin).toContainText(/next month, November 2025/);
  await expect(page.getByText("Oct 2025", { exact: true }).first()).toBeVisible();
});

test("map click puts that province at the top of the bulletin", async ({ page }) => {
  await page.goto("/dashboard?month=2025-11");
  const samar = page.getByRole("button", { name: /^Samar: / });
  await expect(samar).toBeAttached();
  // Leaflet handles DOM click on the path; dispatch avoids the mobile bottom bar overlapping the map.
  await samar.dispatchEvent("click");
  await expect(page).toHaveURL(/province=PH-WSA/);
  await expect(samar).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#top-story")).toContainText("Samar");
  await expect(page.locator("#top-story")).not.toContainText("Northern");
});

test("map layer switch and month timeline", async ({ page }) => {
  await page.goto("/dashboard?month=2025-11");
  await page.getByRole("radio", { name: "Next month" }).click();
  await expect(page.getByText(/^Experimental outlook, December 2025/)).toBeVisible();
  await page.getByRole("button", { name: "Previous month" }).click();
  await expect(page).toHaveURL(/month=2025-10/);
});

test("analytics: date filter narrows the records and CSV export downloads", async ({ page }) => {
  await page.goto("/analytics?province=PH-LEY");
  await page.getByLabel("From").selectOption("2025-06");
  await expect(page).toHaveURL(/from=2025-06/);
  await page.getByLabel("To").selectOption("2025-08");
  await expect(page).toHaveURL(/to=2025-08/);
  const table = page.getByRole("table", { name: /Climate records/ });
  await expect(table.getByRole("row")).toHaveCount(4); // header + 3 months
  await expect(table).toContainText("Jun 2025");
  await expect(table).not.toContainText("May 2025");

  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Export climate CSV" }).click();
  const file = await download;
  const body = await (await file.createReadStream()).toArray();
  const csv = Buffer.concat(body).toString("utf8");
  expect(csv).toContain("# synthetic: true");
  expect(csv.trim().split("\n").filter((l) => l.startsWith("true,")).length).toBe(3);
});

test("predictions page shows both model outputs", async ({ page }) => {
  await page.goto("/predictions?province=PH-LEY&month=2025-11");
  await expect(page.getByRole("heading", { level: 1, name: "Predictions" })).toBeVisible();
  await expect(page.getByText("Decision Tree class").filter({ visible: true }).first()).toBeVisible();
  await expect(page.getByText("KNN regression").filter({ visible: true }).first()).toBeVisible();
  await expect(page.getByText(/Not an official forecast/).filter({ visible: true }).first()).toBeVisible();
});

test("evaluation shows the awaiting state and no metrics", async ({ page }) => {
  await page.goto("/evaluation");
  await expect(page.getByText("Awaiting evaluation")).toHaveCount(2);
  await expect(page.getByText(/\b0\.\d{2,}\b/)).toHaveCount(0);
});

test("all six provinces can be selected", async ({ page }) => {
  await page.goto("/dashboard?month=2025-11");
  await page.getByRole("combobox", { name: "Province" }).click();
  for (const name of ["Biliran", "Eastern Samar", "Leyte", "Northern Samar", "Samar", "Southern Leyte"]) {
    await expect(page.getByRole("option", { name, exact: true })).toBeVisible();
  }
});

test("mobile bottom nav and More sheet", async ({ page, isMobile }) => {
  test.skip(!isMobile, "mobile layout only");
  await page.goto("/dashboard");
  const nav = page.getByRole("navigation", { name: "Main" }).filter({ visible: true });
  await expect(nav.getByRole("link")).toHaveCount(5);
  await nav.getByRole("button", { name: "More" }).click();
  const sheet = page.getByRole("dialog", { name: "More" });
  await expect(sheet.getByRole("link", { name: "Methodology" })).toBeVisible();
  await expect(sheet.getByRole("link", { name: "Evaluation" })).toBeVisible();
  await expect(sheet.getByRole("link", { name: "Sign in" })).toHaveCount(0);
  await sheet.getByRole("link", { name: "Evaluation" }).click();
  await expect(page).toHaveURL(/\/evaluation/);
  await expect(sheet).toBeHidden();
  const width = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(width).toBeLessThanOrEqual(0);
});

test("header has notifications and Sign in; public nav has no admin links", async ({ page }) => {
  await page.goto("/dashboard?month=2025-11");
  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Datasets" })).toHaveCount(0);
  await header.getByRole("button", { name: /^Notifications/ }).click();
  const popup = page.getByRole("dialog", { name: "Notifications" });
  await expect(popup).toBeVisible();
  await expect(popup.getByText(/New data available|Nothing new/).first()).toBeVisible();
});
