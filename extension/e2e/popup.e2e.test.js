import { test, expect } from "@playwright/test";

const manifestPayload = {
  current_lesson_id: "2026-06-03-demo",
  lesson_schema_version: "1",
};

const lessonPayload = {
  lesson_schema_version: "1",
  id: "2026-06-03-demo",
  title: "Lesson of the Day: Github Collaboration",
  steps: ["Define goal", "Build tiny prototype", "Share takeaway"],
  source_provenance: [{ title: "Docs", url: "https://example.com", freshness: "2026-06-03" }],
};

test("popup renders lesson from manifest + lesson payload", async ({ page }) => {
  await page.route("**/published/manifest.json", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(manifestPayload),
    });
  });

  await page.route("**/published/2026-06-03-demo.json", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(lessonPayload),
    });
  });

  await page.goto("file://" + process.cwd() + "/popup.html");
  await expect(page.getByRole("heading", { level: 2 })).toContainText("Lesson of the Day");
  await expect(page.getByText("Live lesson loaded.")).toBeVisible();
  await expect(page.getByText("Schema: 1")).toBeVisible();
});
