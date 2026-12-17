"use strict";

const $ = (id) => document.getElementById(id);
const state = { patientId: "patient-001", logs: [], trend: null, loading: false, saving: false, ready: false };
const shortDate = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" });
const localTime = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit", second: "2-digit" });

function feedback(message, kind = "error") {
  $("feedback").textContent = message;
  $("feedback").dataset.kind = kind;
  $("feedback").hidden = !message;
}

function syncControls() {
  const busy = state.loading || state.saving;
  $("patient-fields").disabled = busy;
  $("symptom-fields").disabled = busy;
  $("save-button").disabled = busy || !state.ready;
  $("clear-button").disabled = busy;
  $("save-button").textContent = state.saving ? "Saving\u2026" : "Save check-in \u2197";
  $("refresh-button").disabled = busy;
  $("symptom-form").setAttribute("aria-busy", String(state.saving));
  $("history-container").setAttribute("aria-busy", String(state.loading));
}

async function api(url, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(data?.error || "The server could not complete this request. Please try again.");
    if (!data) throw new Error("The server returned an unreadable response. Please try again.");
    return data;
  } catch (error) {
    if (error.name === "AbortError") throw new Error("The request timed out. Check your connection.");
    if (error instanceof TypeError) throw new Error("Cannot reach the server. Check your connection and that the app is running.");
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

function cell(row, text) {
  const td = document.createElement("td");
  td.textContent = text;
  row.append(td);
  return td;
}

function renderHistory() {
  const body = $("history-body");
  body.replaceChildren();
  for (const log of state.logs) {
    const row = document.createElement("tr");
    const date = new Date(log.timestamp);
    const dateCell = cell(row, shortDate.format(date));
    const time = document.createElement("span");
    time.className = "entry-time";
    time.textContent = localTime.format(date);
    dateCell.append(time);
    // Patient descriptions are always text, never executable HTML.
    cell(row, log.description);
    const severityCell = cell(row, "");
    const pill = document.createElement("span");
    pill.className = "severity-pill";
    pill.dataset.level = log.severity <= 3 ? "low" : log.severity <= 6 ? "medium" : "high";
    pill.textContent = `${log.severity} / 10`;
    severityCell.append(pill);
    body.append(row);
  }
  $("history-count").textContent = state.logs.length;
  $("total-entries").textContent = state.ready ? state.logs.length : "\u2014";
  $("average-severity").textContent = state.trend?.average_severity?.toFixed(1) ?? "\u2014";
  $("last-entry").textContent = state.logs.length ? shortDate.format(new Date(state.logs.at(-1).timestamp)) : "\u2014";
  $("history-empty").hidden = state.logs.length > 0;
  $("empty-title").textContent = state.loading ? "Opening your journal\u2026" : state.ready ? "A fresh page for you" : "Your journal couldn't be loaded";
  $("empty-copy").textContent = state.loading ? "Your check-ins will appear here." : state.ready ? "Your recorded check-ins will appear here." : "Check your connection, then select Refresh.";
}

async function loadJournal(patientId) {
  state.patientId = patientId;
  state.loading = true;
  state.ready = false;
  state.logs = [];
  state.trend = null;
  $("active-patient").textContent = patientId;
  $("saving-patient").textContent = patientId;
  $("patient-id").value = patientId;
  feedback("");
  syncControls();
  renderHistory();
  try {
    const base = `/api/patients/${encodeURIComponent(patientId)}`;
    const [history, trend] = await Promise.all([api(`${base}/logs`), api(`${base}/trends`)]);
    state.logs = history.logs;
    state.trend = trend;
    state.ready = true;
    return true;
  } catch (error) {
    feedback(`Couldn't load the journal. ${error.message}`);
    return false;
  } finally {
    state.loading = false;
    syncControls();
    renderHistory();
  }
}

$("patient-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (state.loading || state.saving) return;
  const patientId = $("patient-id").value.trim();
  const hasDraft = $("description").value.length > 0 || $("observed-at").value || $("severity").value !== "5";
  if (patientId !== state.patientId && hasDraft) {
    feedback("Save or clear your draft before opening a different patient's journal.");
    return;
  }
  await loadJournal(patientId);
});

$("refresh-button").addEventListener("click", () => {
  if (!state.loading && !state.saving) loadJournal(state.patientId);
});

$("description").addEventListener("input", () => {
  $("description").setCustomValidity("");
  $("character-count").textContent = `${$("description").value.length} / 1000`;
});

$("severity").addEventListener("input", () => {
  const unit = document.createElement("span");
  unit.textContent = "/ 10";
  $("severity-output").replaceChildren(document.createTextNode(`${$("severity").value} `), unit);
});

$("observed-at").addEventListener("input", () => $("observed-at").setCustomValidity(""));

function resetDraft() {
  $("symptom-form").reset();
  $("description").setCustomValidity("");
  $("observed-at").setCustomValidity("");
  $("description").dispatchEvent(new Event("input"));
  $("severity").dispatchEvent(new Event("input"));
}

$("clear-button").addEventListener("click", () => {
  if (state.loading || state.saving) return;
  resetDraft();
  feedback("");
});

$("symptom-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.ready || state.loading || state.saving) return;
  const description = $("description").value.trim();
  if (!description) {
    $("description").setCustomValidity("Please describe your symptom.");
    $("description").reportValidity();
    return;
  }
  const payload = { patient_id: state.patientId, description, severity: Number($("severity").value) };
  if ($("observed-at").value) {
    const observed = new Date($("observed-at").value);
    if (Number.isNaN(observed.getTime()) || observed > new Date()) {
      $("observed-at").setCustomValidity("Choose a valid date and time that isn't in the future.");
      $("observed-at").reportValidity();
      return;
    }
    payload.timestamp = observed.toISOString();
  }
  state.saving = true;
  feedback("");
  syncControls();
  try {
    await api("/api/logs", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    resetDraft();
    const refreshed = await loadJournal(state.patientId);
    feedback(refreshed
      ? "Check-in saved. One small step toward a clearer picture."
      : "Your check-in was saved, but the journal couldn't refresh. Select Refresh to see it.",
    refreshed ? "success" : "error");
  } catch (error) {
    feedback(`${error.message} Your draft is still here. Refresh the journal to check whether it saved before trying again.`);
  } finally {
    state.saving = false;
    syncControls();
  }
});

$("local-timezone").textContent = `Times shown in ${Intl.DateTimeFormat().resolvedOptions().timeZone}`;
loadJournal(state.patientId);
