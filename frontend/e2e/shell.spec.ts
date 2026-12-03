import { expect, test } from "@playwright/test";
import da from "../src/i18n/da.json" with { type: "json" };

const MENU = ["import", "plan", "decisions", "schedule", "send", "rules", "factories", "history"] as const;

test("header shows the product line, the logo, EN, the factory selector and every menu item in Danish", async ({
  page,
}) => {
  await page.goto("/");
  for (const key of MENU) await expect(page.getByTestId(`nav-${key}`)).toContainText(da.menu[key]);
  await expect(page.getByRole("link", { name: da.app.logoAlt })).toBeVisible();
  await expect(page.getByRole("button", { name: da.header.languageSwitchLabel })).toHaveText("EN");
  await expect(page.getByTestId("factory-select")).toBeVisible();
  await expect(page.getByTestId("footer")).toBeVisible();
});

test("every menu item opens its page", async ({ page }) => {
  await page.goto("/");
  for (const key of MENU) {
    await page.getByTestId(`nav-${key}`).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(da.pages[key].title);
  }
});

test("the page fits the window at 1440 px", async ({ page }) => {
  for (const path of ["/hent-ordrer", "/plan", "/tidsplan", "/send-til-m3", "/planlaegningsregler"]) {
    await page.goto(path);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, path).toBeLessThanOrEqual(0);
  }
});

test("language switch changes the interface to English and back", async ({ page }) => {
  await page.goto("/plan");
  await page.getByRole("button", { name: da.header.languageSwitchLabel }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Plan");
  await expect(page.getByTestId("nav-import")).toContainText("Load orders");
  await page.getByRole("button", { name: "Skift til dansk" }).click();
  await expect(page.getByTestId("nav-import")).toContainText(da.menu.import);
});

test("rule library shows rules grouped by step with plain sentences", async ({ page }) => {
  await page.goto("/planlaegningsregler");
  await expect(page.getByRole("heading", { name: da.steps["1"] })).toBeVisible();
  await expect(page.getByTestId("rule-R08")).toContainText("Ordrerne lægges i rækkefølge efter");
});
