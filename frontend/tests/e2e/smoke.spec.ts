import { test, expect } from "@playwright/test";

/** E2E smoke tests. These need both the frontend (`npm run dev`) and backend
 * (`uvicorn app.main:app`) running locally — see docs/TESTING.md. */

test.describe("Landing page", () => {
  test("shows the NEBULA hero and module list", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /one core/i })).toBeVisible();
    await expect(page.getByText("Personal Assistant")).toBeVisible();
    await expect(page.getByText("Live")).toBeVisible();
  });

  test("navigates to chat from the hero CTA", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: /talk to your assistant/i }).click();
    await expect(page).toHaveURL(/\/chat/);
  });
});

test.describe("Chat page", () => {
  test("shows the empty state before any message is sent", async ({ page }) => {
    await page.goto("/chat");
    await expect(page.getByText(/your assistant remembers/i)).toBeVisible();
  });

  test("composer accepts input and the send button enables", async ({ page }) => {
    await page.goto("/chat");
    const textarea = page.getByPlaceholder(/message your assistant/i);
    await textarea.fill("Hello NEBULA");
    const sendButton = page.getByLabel(/send message/i);
    await expect(sendButton).toBeEnabled();
  });
});

test.describe("Dashboard", () => {
  test("shows Tasks and Memory sections", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByText("Tasks")).toBeVisible();
    await expect(page.getByText("Memory")).toBeVisible();
  });
});

test.describe("Settings", () => {
  test("allows adding a preference key/value", async ({ page }) => {
    await page.goto("/settings");
    await page.getByPlaceholder(/key, e.g. response_style/i).fill("tone");
    await page.getByPlaceholder(/value, e.g. concise/i).fill("friendly");
    await expect(page.getByRole("button", { name: "Save" })).toBeEnabled();
  });
});
