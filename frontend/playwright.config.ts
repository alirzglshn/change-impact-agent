import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30000,
  use: {
    baseURL: process.env.TRIBUNAL_BROWSER_URL || "http://localhost:3000",
    launchOptions: { executablePath: process.env.TRIBUNAL_CHROME_PATH },
  },
});
