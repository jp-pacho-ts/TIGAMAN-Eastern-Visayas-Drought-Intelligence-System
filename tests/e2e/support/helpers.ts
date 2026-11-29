import { expect, type Page } from "@playwright/test";
import { ADMIN, API_PORT } from "./env";

export const API = `http://localhost:${API_PORT}/api/v1`;

/** base-ui Select: open the combobox by its accessible name, then pick the option. */
export async function pick(page: Page, combobox: string, option: string | RegExp) {
  await page.getByRole("combobox", { name: combobox }).click();
  await page.getByRole("option", { name: option, exact: typeof option === "string" }).click();
}

export async function signIn(page: Page, user = ADMIN, next = "/admin") {
  await page.goto(`/login?next=${encodeURIComponent(next)}`);
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password").fill(user.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(next.replace(/[/?]/g, "\$&") + "$"));
}

/** Wait until the service worker controls the page, so later offline reloads go through it. */
export async function waitForServiceWorker(page: Page) {
  await page.evaluate(() => navigator.serviceWorker.ready);
  if (!(await page.evaluate(() => !!navigator.serviceWorker.controller))) await page.reload();
  await expect.poll(() => page.evaluate(() => !!navigator.serviceWorker.controller)).toBe(true);
}
