import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  use: { baseURL: process.env.WEB_URL ?? "http://localhost:5173", viewport: { width: 1440, height: 900 } },
  webServer: process.env.WEB_URL
    ? undefined
    : { command: "npm run dev -- --port 5173", url: "http://localhost:5173", reuseExistingServer: true },
});
