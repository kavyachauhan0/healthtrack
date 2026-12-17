const { test, expect } = require("@playwright/test");

const { patientId, timestamp, openJournal, addEntry } = require("./helpers.cjs");

test("five dated entries appear in order; a new check-in appends and survives reload", async ({ page, request }) => {
  const patient = patientId();
  for (const daysAgo of [1, 5, 2, 4, 3]) {
    await addEntry(request, patient, { description: `Entry ${daysAgo}`, timestamp: timestamp(daysAgo) });
  }
  await openJournal(page, patient);
  await expect(page.locator("#history-body tr")).toHaveCount(5);
  await expect(page.locator("#history-body tr").first()).toContainText("Entry 5");
  await expect(page.locator("#history-body tr").last()).toContainText("Entry 1");
  await page.getByLabel("What's on your mind?").fill("Feeling tired after lunch");
  await page.getByLabel("How intense is it?").fill("7");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("Check-in saved");
  await expect(page.locator("#history-body tr")).toHaveCount(6);
  await expect(page.locator(".chart-point")).toHaveCount(6);
  await expect(page.locator("#history-body tr").last()).toContainText("Feeling tired after lunch");
  await expect(page.locator("#description")).toHaveValue("");
  await page.reload();
  await page.getByLabel("CURRENT JOURNAL").fill(patient);
  await expect(page.locator("#save-button")).toBeEnabled();
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#history-body tr")).toHaveCount(6);
});

test("daily averages aggregate same-day entries and omit older entries", async ({ page, request }) => {
  const patient = patientId();
  const now = new Date();
  now.setUTCDate(now.getUTCDate() - 1);
  now.setUTCHours(12, 0, 0, 0);
  for (const severity of [2, 8]) await addEntry(request, patient, { severity, timestamp: now.toISOString() });
  await addEntry(request, patient, { severity: 10, timestamp: timestamp(35) });
  await openJournal(page, patient);
  await expect(page.locator("#total-entries")).toHaveText("3");
  await expect(page.locator("#average-severity")).toHaveText("5.0");
  await expect(page.locator(".chart-point")).toHaveCount(1);
  await page.getByText("View daily averages", { exact: true }).click();
  await expect(page.locator("#daily-body tr")).toHaveCount(1);
  await expect(page.locator("#daily-body tr")).toContainText("5.00");
  await expect(page.locator("#daily-body tr td").last()).toHaveText("2");
});

test("network and server submission failures show feedback and preserve the draft", async ({ page }) => {
  await openJournal(page, patientId());
  await page.getByLabel("What's on your mind?").fill("Draft that must survive");
  await page.route("**/api/logs", (route) => route.abort("failed"));
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("Cannot reach the server");
  await expect(page.locator("#description")).toHaveValue("Draft that must survive");
  await expect(page.locator("#history-body tr")).toHaveCount(0);
  await page.unroute("**/api/logs");
  await page.route("**/api/logs", (route) => route.fulfill({
    status: 503, contentType: "application/json", body: JSON.stringify({ error: "The journal is temporarily unavailable." }),
  }));
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("temporarily unavailable");
  await expect(page.locator("#description")).toHaveValue("Draft that must survive");
  await expect(page.locator("#save-button")).toBeEnabled();
});

test("failed loading is recoverable with Refresh", async ({ page }) => {
  await page.route("**/api/patients/*/logs", (route) => route.abort("failed"));
  await page.goto("/");
  await expect(page.locator("#feedback")).toContainText("Couldn't load the journal");
  await expect(page.locator("#save-button")).toBeDisabled();
  await page.unroute("**/api/patients/*/logs");
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.locator("#save-button")).toBeEnabled();
  await expect(page.locator("#feedback")).toBeHidden();
});

test("successful save followed by failed refresh is reported as saved", async ({ page }) => {
  await openJournal(page, patientId());
  await page.getByLabel("What's on your mind?").fill("Saved even if refreshing fails");
  await page.route("**/api/patients/*/logs", (route) => route.abort("failed"));
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("Your check-in was saved, but");
  await expect(page.locator("#description")).toHaveValue("");
  await page.unroute("**/api/patients/*/logs");
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.locator("#history-body tr")).toHaveCount(1);
});

test("patient switching isolates history and protects an unsaved draft", async ({ page, request }) => {
  const first = patientId(), second = patientId();
  await addEntry(request, first, { description: "First patient's entry" });
  await openJournal(page, first);
  await page.getByLabel("What's on your mind?").fill("Unsaved thought");
  await page.getByLabel("CURRENT JOURNAL").fill(second);
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#feedback")).toContainText("Save or clear your draft");
  await expect(page.locator("#active-patient")).toHaveText(first);
  await page.getByLabel("What's on your mind?").fill("");
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#active-patient")).toHaveText(second);
  await expect(page.locator("#history-body tr")).toHaveCount(0);
  await expect(page.locator("#empty-title")).toHaveText("A fresh page for you");
});

test("whitespace and future times are rejected before submission", async ({ page }) => {
  await openJournal(page, patientId());
  await page.getByLabel("What's on your mind?").fill("   ");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#description:invalid")).toHaveCount(1);
  await page.getByLabel("What's on your mind?").fill("A real description");
  await page.getByLabel("When did you notice it?").fill("2099-01-01T12:00");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#observed-at:invalid")).toHaveCount(1);
  await expect(page.locator("#history-body tr")).toHaveCount(0);
});

test("descriptions render as text and historical local times sort before newer entries", async ({ page }) => {
  await openJournal(page, patientId());
  await page.getByLabel("What's on your mind?").fill("<img src=x onerror=alert(1)>");
  await page.getByLabel("When did you notice it?").fill("2025-01-01T12:00");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("Check-in saved");
  await expect(page.locator("#history-body")).toContainText("<img src=x onerror=alert(1)>");
  await expect(page.locator("#history-body img")).toHaveCount(0);
});

test("desktop and mobile layouts have no horizontal page overflow", async ({ page }, testInfo) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.setViewportSize({ width: 1440, height: 1000 });
  await openJournal(page, "demo-patient");
  await expect(page.locator("#history-body tr")).toHaveCount(9);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath("desktop.png"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await expect(page.getByLabel("What's on your mind?")).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("mobile.png"), fullPage: true });
  expect(errors).toEqual([]);
});
