import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, test } from "@playwright/test";
import da from "../src/i18n/da.json" with { type: "json" };

/** A CMS100 export built from the committed golden orders (seed/golden). Never client data. */
function goldenExport(): Buffer {
  const seed = (name: string) => readFileSync(fileURLToPath(new URL(`../../seed/${name}`, import.meta.url)), "utf8");
  const rows = (text: string) => {
    const [head, ...lines] = text.trim().split(/\r?\n/);
    const keys = head.split(",");
    return lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [keys[i], v])));
  };
  const mapping = rows(seed("cms100_import_mapping.csv"));
  const golden = rows(seed("golden/master_sort_keys.csv"));
  const from: Record<string, string> = {
    order_no: "mo_no",
    gtc: "gtc",
    item_group: "item_group",
    product_no: "product",
    item_name: "name",
  };
  const lines = [mapping.map((m) => m.export_header).join(";")];
  for (const g of golden) lines.push(mapping.map((m) => (from[m.canonical_field] ? g[from[m.canonical_field]] : "")).join(";"));
  return Buffer.from(lines.join("\n"), "utf8");
}

test("planner flow: load orders, see the plan, explain a placement, schedule every block, send", async ({ page }) => {
  test.setTimeout(90_000);
  await page.goto("/hent-ordrer");
  await page.getByTestId("file-input").setInputFiles({ name: "golden.csv", mimeType: "text/csv", buffer: goldenExport() });
  await expect(page.locator(".report")).toBeVisible();
  await page.getByRole("button", { name: new RegExp(da.pages.import.makePlan) }).click();

  await expect(page).toHaveURL(/\/plan$/);
  const grid = page.getByTestId("plan-grid");
  await expect(grid.locator(".grid__row:not(.grid__head)").first()).toBeVisible();
  await grid.locator(".grid__row:not(.grid__head)").first().click();
  await expect(page.getByRole("dialog")).toContainText(da.pages.why.title);
  await page.keyboard.press("Escape");

  await page.getByTestId("nav-schedule").click();
  const groups = page.getByRole("checkbox", { name: /^Vælg alle blokke i/ });
  const n = await groups.count();
  for (let i = 0; i < n; i++) await groups.nth(i).click();
  const bar = page.getByTestId("actionbar");
  await bar.locator("input[type=date]").fill("2026-10-01");
  await bar.locator("input[type=time]").fill("07:00");
  await bar.locator("input[inputmode=numeric]").fill("202641001");
  await bar.getByRole("button", { name: da.pages.schedule.apply }).click();
  await expect(bar).toBeHidden();

  await page.getByTestId("nav-send").click();
  const download = page.getByRole("link", { name: da.pages.send.download });
  await expect(download).not.toHaveAttribute("aria-disabled", "true");
  const [file] = await Promise.all([page.waitForEvent("download"), download.click()]);
  expect(file.suggestedFilename()).toMatch(/\.xlsx$/);
});
