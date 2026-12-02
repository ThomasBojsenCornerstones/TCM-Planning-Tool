import { expect, test } from "@playwright/test";
import da from "../src/i18n/da.json" with { type: "json" };

const MENU = ["import", "plan", "decisions", "schedule", "send", "rules", "factories", "history"] as const;

test("header shows the menu in Danish, the logo, EN and the factory selector", async ({ page }) => {
  await page.goto("/");
  const nav = page.getByRole("navigation");
  for (const key of MENU) await expect(nav.getByRole("link", { name: da.menu[key], exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: da.app.logoAlt })).toBeVisible();
  await expect(page.getByRole("button", { name: da.header.languageSwitchLabel })).toHaveText("EN");
  await expect(page.getByTestId("factory-select")).toBeVisible();
  await expect(page.getByTestId("footer")).toBeVisible();
});

test("every menu item opens its page", async ({ page }) => {
  await page.goto("/");
  for (const key of MENU) {
    await page.getByRole("navigation").getByRole("link", { name: da.menu[key], exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(da.pages[key].title);
  }
});

test("language switch changes the interface to English and back", async ({ page }) => {
  await page.goto("/plan");
  await page.getByRole("button", { name: da.header.languageSwitchLabel }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Plan");
  await expect(page.getByRole("link", { name: "Load orders" })).toBeVisible();
  await page.getByRole("button", { name: "Skift til dansk" }).click();
  await expect(page.getByRole("link", { name: da.menu.import })).toBeVisible();
});

test("rule library shows rules grouped by step with plain sentences", async ({ page }) => {
  await page.goto("/planlaegningsregler");
  await expect(page.getByRole("heading", { name: da.steps["1"] })).toBeVisible();
  await expect(page.getByTestId("rule-R08")).toContainText("Ordrerne lægges i rækkefølge efter");
});
