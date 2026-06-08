/**
 * Frontend E2E tests — matches current UI as of 2026-05-20
 *
 * Prerequisites:
 *   make dev   (backend :8123 + frontend :3000)
 *   USE_INLINE_PDF=true in backend/.env
 *
 * Run:
 *   cd frontend && npx playwright test --headed
 *   cd frontend && npx playwright test tests/e2e/full_flow.spec.ts --headed --timeout=180000
 *
 * Auth: injects localStorage directly — no real password check (signIn hashes email only).
 * S3 PUT: intercepted — no real bucket needed.
 * Bedrock: real AWS call (set AWS_PROFILE or AWS_ACCESS_KEY_ID in env).
 */

import { test, expect, Page } from "@playwright/test";
import path from "path";

const FIXTURE_PDF = path.resolve(__dirname, "fixtures/sample-rate-card.pdf");
const TEST_EMAIL  = "playwright@test.local";
const TEST_PASS   = "any-password"; // signIn() ignores password

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Inject auth user via localStorage — matches auth.ts KEY="rea_user" */
async function injectAuth(page: Page) {
  await page.evaluate((email: string) => {
    const user = {
      id:    btoa(email),
      name:  email.split("@")[0],
      email,
    };
    localStorage.setItem("rea_user", JSON.stringify(user));
  }, TEST_EMAIL);
}

/** Intercept S3 presigned PUT requests — return 200 without hitting real S3 */
async function interceptS3Put(page: Page) {
  await page.route(/s3\.amazonaws\.com/, (route) => {
    if (route.request().method() === "PUT") {
      route.fulfill({ status: 200, body: "" });
    } else {
      route.continue();
    }
  });
}

// ---------------------------------------------------------------------------
// Test 1 — Login page
// ---------------------------------------------------------------------------

test("login page renders and accepts credentials", async ({ page }) => {
  await page.goto("/login");
  await expect(page.locator("h1")).toContainText("Sign in");
  await page.fill("#email", TEST_EMAIL);
  await page.fill("#password", TEST_PASS);
  await page.click("button[type='submit']");
  await expect(page).toHaveURL(/dashboard/, { timeout: 10000 });
});

// ---------------------------------------------------------------------------
// Test 2 — Dashboard loads
// ---------------------------------------------------------------------------

test("dashboard loads with new session button", async ({ page }) => {
  await page.goto("/login");
  await injectAuth(page);
  await page.goto("/dashboard");
  await expect(page.locator("h1")).toContainText("Sessions");
  await expect(page.locator("button:has-text('New session')")).toBeVisible();
});

// ---------------------------------------------------------------------------
// Test 3 — New session navigates to session page
// ---------------------------------------------------------------------------

test("new session button creates session and navigates", async ({ page }) => {
  await page.goto("/login");
  await injectAuth(page);
  await page.goto("/dashboard");
  await page.click("button:has-text('New session')");
  await expect(page).toHaveURL(/\/session\//, { timeout: 10000 });
});

// ---------------------------------------------------------------------------
// Test 4 — Session page renders chat UI
// ---------------------------------------------------------------------------

test("session page renders CopilotChat", async ({ page }) => {
  await page.goto("/login");
  await injectAuth(page);
  await page.goto("/dashboard");
  await page.click("button:has-text('New session')");
  await expect(page).toHaveURL(/\/session\//, { timeout: 10000 });
  // CopilotKit renders a textarea for chat input
  await expect(page.locator("textarea, input[placeholder*='upload' i], input[placeholder*='ask' i]").first()).toBeVisible({ timeout: 15000 });
});

// ---------------------------------------------------------------------------
// Test 5 — Full agent flow (requires live backend + AWS Bedrock)
//
// This is the golden-path E2E test. It uploads a PDF via the CopilotKit
// attachment button, waits for the plan card, confirms, then waits for
// the approval card and approves export.
// ---------------------------------------------------------------------------

test("full agent flow: upload PDF → confirm plan → approve export → download link", async ({ page }) => {
  await interceptS3Put(page);
  await page.goto("/login");
  await injectAuth(page);
  await page.goto("/dashboard");

  // Create a new session
  await page.click("button:has-text('New session')");
  await expect(page).toHaveURL(/\/session\//, { timeout: 10000 });

  // Wait for CopilotKit to mount
  await expect(
    page.locator("textarea, input[placeholder*='upload' i], input[placeholder*='ask' i]").first()
  ).toBeVisible({ timeout: 15000 });

  // Upload via CopilotKit attachment — trigger the hidden file input
  // CopilotKit renders an <input type="file"> that we can set files on directly.
  const fileChooserPromise = page.waitForEvent("filechooser");
  const attachBtn = page.locator("button[title*='attach' i], button[aria-label*='attach' i], button:has(svg)").last();
  // Fallback: set files directly on the hidden file input if the button isn't labelled
  const fileInput = page.locator("input[type='file']").first();
  const inputCount = await fileInput.count();
  if (inputCount > 0) {
    // Expose hidden file input and set file directly
    await page.evaluate(() => {
      const el = document.querySelector<HTMLInputElement>("input[type='file']");
      if (el) el.style.cssText = "position:fixed;top:0;left:0;width:50px;height:50px;opacity:0.01;z-index:9999;";
    });
    await fileInput.setInputFiles(FIXTURE_PDF);
  } else {
    const chooser = await fileChooserPromise;
    await chooser.setFiles(FIXTURE_PDF);
  }

  // Backend receives s3_keys → chat_node → ingest_node → plan_generation_node
  // Plan card appears as a HITL interrupt with a "Confirm" button
  // Allow up to 3 minutes for Bedrock plan generation (4 rounds × 45s max)
  await expect(page.locator("button:has-text('Confirm')").first()).toBeVisible({ timeout: 180000 });

  // Confirm the extraction plan
  await page.click("button:has-text('Confirm')");

  // Wait for approval card — extraction_node runs then approval_hitl_node interrupts
  await expect(
    page.locator("button:has-text('Approve and Export'), button:has-text('Approve Anyway')").first()
  ).toBeVisible({ timeout: 120000 });

  // Approve and export
  await page.locator("button:has-text('Approve and Export'), button:has-text('Approve Anyway')").first().click();

  // Download link appears in status bar when phase === "exported"
  await expect(page.locator("a:has-text('Download LifePRO CSV')")).toBeVisible({ timeout: 60000 });

  const href = await page.locator("a:has-text('Download LifePRO CSV')").getAttribute("href");
  expect(href).toBeTruthy();
  expect(href).toMatch(/https?:\/\//);
});
