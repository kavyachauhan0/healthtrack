const { expect } = require("@playwright/test");
const { randomUUID } = require("node:crypto");

const patientId = () => `ui-${randomUUID()}`;
const timestamp = (daysAgo = 0) => new Date(Date.now() - daysAgo * 86400000 - 60000).toISOString();

async function openJournal(page, patient) {
  await page.goto("/");
  await expect(page.locator("#save-button")).toBeEnabled();
  await page.getByLabel("CURRENT JOURNAL").fill(patient);
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.locator("#active-patient")).toHaveText(patient);
  await expect(page.locator("#save-button")).toBeEnabled();
}

async function addEntry(request, patient, changes = {}) {
  const response = await request.post("/api/logs", {
    data: { patient_id: patient, description: "A mild headache", severity: 4, ...changes },
  });
  expect(response.status()).toBe(201);
}

module.exports = { patientId, timestamp, openJournal, addEntry };
