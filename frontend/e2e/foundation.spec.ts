import { createHash, randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("registers, runs a real job, receives SSE, and reads the persisted result", async ({
  page,
}) => {
  const username = "browser-" + randomUUID();
  const password = "a durable local passphrase";
  await page.goto("/jobs");
  await expect(page).toHaveURL(/\/sign-in$/);
  await page.getByRole("link", { name: "Create an account" }).click();
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("heading", { name: "Jobs", exact: true }),
  ).toBeVisible();
  const stream = page.waitForResponse(
    (response) =>
      response.url().endsWith("/events") &&
      response.headers()["content-type"]?.includes("text/event-stream") ===
        true,
  );
  await page.getByRole("button", { name: "Run checksum job" }).click();
  await stream;
  const expected = createHash("sha256");
  for (let i = 0; i < 8; i += 1) expected.update(Buffer.alloc(1048576, i));
  const digest = expected.digest("hex");
  await expect(page.getByText(digest, { exact: true })).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveAttribute("value", "100");
  await expect(page.getByText("Attempt 1 · 12%")).toBeVisible();
  await expect(page.getByText("Attempt 1 · 100%")).toBeVisible();
  await page.reload();
  await expect(page.getByText(digest, { exact: true })).toBeVisible();
  await expect(page.getByText("Attempt 1 · 12%")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/sign-in$/);
  expect((await page.request.get("/api/v1/jobs")).status()).toBe(401);
});
