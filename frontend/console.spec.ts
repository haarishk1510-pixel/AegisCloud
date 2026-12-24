import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
async function signIn(page: Page, role: string) {
  await page.goto("/");
  await page
    .getByLabel("Access token")
    .fill(readFileSync("../.local/" + role + ".token", "utf8").trim());
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Nodes ready")).toBeVisible({ timeout: 16000 });
}
test("administrator saves and retrieves live inventory", async ({ page }) => {
  await signIn(page, "admin");
  await page.screenshot({
    path: "../.local/overview.png",
    fullPage: true,
    animations: "disabled",
  });
  await page.getByRole("button", { name: "Take snapshot" }).click();
  const msg = page.getByRole("status");
  await expect(msg).toContainText("saved");
  const id = (await msg.innerText()).match(/#\d+/)![0];
  await page.getByRole("button", { name: "Security" }).click();
  await expect(page.getByText(/Security report/)).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await signIn(page, "viewer");
  await page.getByRole("button", { name: "Snapshots" }).click();
  await page.getByText("Snapshot " + id, { exact: true }).click();
  await expect(
    page
      .locator("details[open]")
      .getByText("aegis-control-plane", { exact: true }),
  ).toBeVisible();
});
test("viewer navigation, graph, topology and logs", async ({ page }) => {
  await signIn(page, "viewer");
  await expect(page.getByText("Take snapshot")).toHaveCount(0);
  await page.getByText("Memory", { exact: true }).click();
  await page.getByLabel("Time range").selectOption("5");
  await expect(page.locator(".plot svg")).toBeVisible();
  await page.getByRole("button", { name: /1 Node$/ }).click();
  await expect(page.locator(".selection")).toContainText("aegis-control-plane");
  for (const name of [
    "Resources",
    "Deployments",
    "Incidents",
    "Security",
    "Event logs",
  ]) {
    await page.locator("nav").getByText(name).click();
    await expect(page.locator("h1")).toHaveText(name);
    if (name === "Security")
      await expect(
        page.getByText("Administrator access required"),
      ).toBeVisible();
  }
  await page.getByRole("searchbox").fill("verified");
  await page.locator(".logs summary").first().click();
  await expect(page.locator(".logs pre").first()).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Access token")).toBeVisible();
});
test("mobile dark mode", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page, "viewer");
  expect(
    await page
      .locator(".tick span")
      .first()
      .evaluate((e) => e.clientHeight),
  ).toBeLessThan(23);
  await page.getByLabel("Toggle theme").click();
  await expect(page.locator(".dark")).toBeVisible();
  await page.screenshot({
    path: "../.local/mobile.png",
    fullPage: true,
    animations: "disabled",
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  await page.getByLabel("Open navigation").click();
  await page.locator("nav").getByText("Resources").click();
  await expect(
    page.getByText("aegis-control-plane", { exact: true }),
  ).toBeVisible();
});

test("incident review UI with intercepted write leaves lab records unchanged", async ({
  page,
}) => {
  await signIn(page, "admin");
  await page.locator("nav").getByText("Incidents").click();
  await page
    .locator(".feed summary")
    .filter({ hasText: /Degraded|Deadline exceeded|Anomaly/ })
    .first()
    .click();
  await page.route("**/api/events/*/acknowledge", (route) =>
    route.fulfill({ json: {} }),
  );
  await page.getByRole("button", { name: /Acknowledge event/ }).click();
  await expect(page.getByRole("status")).toContainText(
    "Recovery state unchanged",
  );
});
test("automatic refresh reads another set of live measurements", async ({
  page,
}) => {
  await signIn(page, "viewer");
  const response = await page.waitForResponse(
    (r) => r.url().endsWith("/api/measurements"),
    { timeout: 23000 },
  );
  expect(response.ok()).toBeTruthy();
});

test("backup permissions and isolated recovery", async ({ page }) => {
  test.setTimeout(150000);
  await signIn(page, "viewer");
  await page.locator("nav").getByText("Backups").click();
  await expect(page.getByText("Administrator access required")).toBeVisible();
  await expect(page.getByText("Create backup")).toHaveCount(0);
  await page.getByLabel("Sign out").click();
  await signIn(page, "admin");
  await page.locator("nav").getByText("Backups").click();
  await page.getByText("Create backup").click();
  await expect(page.getByRole("status")).toContainText(
    "Encrypted backup saved",
    { timeout: 100000 },
  );
  await expect(
    page.getByText("No MinIO restore test recorded").first(),
  ).toBeVisible();
  await page.getByText("Test restore").first().click();
  await expect(page.getByRole("status")).toContainText("Restore verified", {
    timeout: 30000,
  });
  await expect(
    page.locator("main section").nth(1).getByText("MinIO restore verified"),
  ).toBeVisible();
  await page.screenshot({ path: "../.local/backups-page.png", fullPage: true });
});
