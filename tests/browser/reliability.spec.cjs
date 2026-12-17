const { test, expect } = require("@playwright/test");
const { patientId, timestamp, openJournal, addEntry } = require("./helpers.cjs");

function day(daysAgo) {
  const value = new Date();
  value.setUTCDate(value.getUTCDate() - daysAgo);
  value.setUTCHours(12, 0, 0, 0);
  return value.toISOString();
}

test("an HTML server error preserves every draft field and allows retry", async ({ page }) => {
  await openJournal(page, patientId());
  await page.locator("#description").fill("Keep this observation");
  await page.locator("#severity").fill("8");
  await page.locator("#observed-at").fill("2025-01-01T12:00");
  await page.route("**/api/logs", route => route.fulfill({
    status: 500, contentType: "text/html", body: "<h1>Server error</h1>",
  }));
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("The server could not complete this request");
  await expect(page.locator("#description")).toHaveValue("Keep this observation");
  await expect(page.locator("#severity")).toHaveValue("8");
  await expect(page.locator("#observed-at")).toHaveValue("2025-01-01T12:00");
  await page.unroute("**/api/logs");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.locator("#feedback")).toContainText("Check-in saved");
  await expect(page.locator("#history-body tr")).toHaveCount(1);
  await expect(page.locator("#description")).toHaveValue("");
  await expect(page.locator("#severity")).toHaveValue("5");
  await expect(page.locator("#observed-at")).toHaveValue("");
});

test("an in-flight save locks controls and ignores repeated submissions", async ({ page }) => {
  await openJournal(page, patientId());
  let release;
  let posts = 0;
  await page.route("**/api/logs", async route => {
    posts++;
    await new Promise(resolve => { release = resolve; });
    await route.continue();
  });
  await page.locator("#description").fill("One observation");
  await page.getByRole("button", { name: "Save check-in" }).click();
  try {
    await expect.poll(() => typeof release).toBe("function");
    await expect(page.locator("#save-button")).toBeDisabled();
    await expect(page.locator("#patient-id")).toBeDisabled();
    await expect(page.locator("#clear-button")).toBeDisabled();
    await page.evaluate(() => document.querySelector("#symptom-form").dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true })
    ));
    expect(posts).toBe(1);
  } finally {
    if (release) release();
  }
  await expect(page.locator("#feedback")).toContainText("Check-in saved");
  await expect(page.locator("#history-body tr")).toHaveCount(1);
  expect(posts).toBe(1);
});

test("rating-only drafts are protected and Clear resets them", async ({ page }) => {
  const first = patientId(), second = patientId();
  await openJournal(page, first);
  await page.locator("#severity").fill("7");
  await page.locator("#patient-id").fill(second);
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#feedback")).toContainText("Save or clear your draft");
  await expect(page.locator("#saving-patient")).toHaveText(first);
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.locator("#severity")).toHaveValue("5");
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#active-patient")).toHaveText(second);
  await expect(page.locator("#history-body tr")).toHaveCount(0);
});

test("chart points and daily values match the API and distinguish gaps", async ({ page, request }) => {
  const patient = patientId();
  for (const [severity, daysAgo] of [[2, 5], [8, 5], [7, 4], [3, 1]]) {
    await addEntry(request, patient, { severity, timestamp: day(daysAgo) });
  }
  await openJournal(page, patient);
  const response = await request.get(`/api/patients/${patient}/trends`);
  const trend = await response.json();
  const recorded = trend.days.filter(value => value.count);
  await expect(page.locator(".chart-point")).toHaveCount(3);
  await expect(page.locator(".chart-line")).toHaveCount(1);
  await expect(page.locator(".chart-bridge")).toHaveCount(1);
  await page.getByText("View daily averages", { exact: true }).click();
  await expect(page.locator("#daily-body tr")).toHaveCount(3);
  for (let index = 0; index < recorded.length; index++) {
    const value = recorded[index];
    await expect(page.locator(".chart-point title").nth(index)).toContainText(`${value.average_severity} / 10`);
    const cells = page.locator("#daily-body tr").nth(index).locator("td");
    await expect(cells.nth(0)).toHaveText(value.date);
    await expect(cells.nth(1)).toHaveText(value.average_severity.toFixed(2));
    await expect(cells.nth(2)).toHaveText(String(value.count));
  }
});

test("empty and older histories have no points; a single day has one accessible value", async ({ page, request }) => {
  await openJournal(page, patientId());
  await expect(page.locator("#chart-empty")).toContainText("No check-ins");
  await expect(page.locator(".chart-point")).toHaveCount(0);
  const old = patientId();
  await addEntry(request, old, { timestamp: timestamp(35) });
  await openJournal(page, old);
  await expect(page.locator("#total-entries")).toHaveText("1");
  await expect(page.locator(".chart-point")).toHaveCount(0);
  const single = patientId();
  await addEntry(request, single, { severity: 6, timestamp: day(1) });
  await openJournal(page, single);
  await expect(page.locator(".chart-point")).toHaveCount(1);
  await expect(page.locator(".chart-line, .chart-bridge")).toHaveCount(0);
  await page.locator(".daily-details summary").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#daily-body")).toBeVisible();
  await expect(page.locator("#daily-body")).toContainText("6.00");
});

test("timed-out submissions preserve the draft without automatic retries", async ({ page }) => {
  await openJournal(page, patientId());
  await page.clock.install();
  let posts = 0;
  await page.route("**/api/logs", route => {
    posts++;
    // Leave the request unanswered so the application's AbortController handles it.
  });
  await page.locator("#description").fill("A draft during a slow connection");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect.poll(() => posts).toBe(1);
  await page.clock.runFor(13000);
  await expect(page.locator("#feedback")).toContainText("timed out");
  await expect(page.locator("#description")).toHaveValue("A draft during a slow connection");
  await expect(page.locator("#save-button")).toBeEnabled();
  expect(posts).toBe(1);
});
