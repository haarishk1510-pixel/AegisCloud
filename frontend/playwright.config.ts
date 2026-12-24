import { defineConfig } from "@playwright/test";
export default defineConfig({
  outputDir: "../.local/playwright",
  workers: 1,
  use: {
    channel: "chrome",
    baseURL: "http://127.0.0.1:8000",
    viewport: { width: 1440, height: 990 },
  },
});
