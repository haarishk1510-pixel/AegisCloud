// Capture only the authenticated overview. Review screenshots before committing.
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 960 },
  });
  await page.goto("http://127.0.0.1:8000/");
  await page
    .getByLabel("Access token")
    .fill(readFileSync("../.local/viewer.token", "utf8").trim());
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("Nodes ready").waitFor({ timeout: 15000 });
  await page.evaluate(() => document.fonts.ready);
  const save = (name) =>
    page.screenshot({
      path: "../.local/" + name + ".png",
      animations: "disabled",
      fullPage: true,
    });
  await save("desktop");
  await page.getByLabel("Toggle theme").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await save("phone");
} finally {
  await browser.close();
}
