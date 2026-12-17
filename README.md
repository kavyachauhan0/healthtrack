# HealthTrack

A patient symptom journal for the AidenAI AI/ML Intern build round.
Patients will record symptoms, review their history, and view daily severity
averages over the last 30 days.

## Current checkpoint

**8 of 10 - severity chart and daily averages.** Patients can record
symptoms, review chronological history, and visualize daily severity over the
last 30 UTC dates. An accessible daily averages table provides exact values.
All requested functional features are implemented; regression tests, hardening,
and final submission documentation remain in checkpoints 9 and 10.

See [the build plan](docs/BUILD_PLAN.md) for the ten implementation checkpoints.

## Scope

- Store patient ID, symptom description, integer severity from 1 to 10, and timestamp.
- Validate submissions on the server and return clear errors.
- Retrieve a patient's entries in ascending timestamp order.
- Provide a responsive form, history table, and submission failure feedback.
- Plot daily average severity over the last 30 days.

Authentication, live deployment, and external health integrations are outside the
assessment scope. No language model, Groq/Gemini account, or API key is required.

## Technical choices

| Component | Choice | Reason |
| --- | --- | --- |
| Backend | Python 3.11+ and Flask | A small API with one local server |
| Storage | SQLite through Python's `sqlite3` module | Persistent storage without a separate database service |
| Interface | HTML, CSS, and plain JavaScript | A small interface without a frontend build step |
| API tests | pytest and Flask's test client | Test validation and storage against isolated temporary databases |

## Set up on Windows

Run these commands from the `healthtrack` repository in PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Use Python 3.11 or newer. Calling the virtual environment's Python directly
avoids changing PowerShell execution policy or activating the environment.

## Run and test

```powershell
.\.venv\Scripts\python.exe -m flask --app app run
```

The server uses `http://127.0.0.1:5000` and creates
`instance/healthtrack.sqlite3` automatically. Open `http://127.0.0.1:5000` in
your browser to view the journal. The interface and APIs share the same server;
there is no frontend build command or external asset download.

Run the current automated tests in another terminal:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The suite has **93 passing tests**: 22 database tests, 44 submission API
tests, 13 history tests, and 14 trends tests. Coverage includes storage,
validation, rollback, persistence across restarts, chronological ordering,
patient filtering, UTC calendar windows, leap years, daily and overall averages,
missing days, and safe errors. Tests use disposable SQLite files and never read
or modify the local patient journal.

## Use the journal

1. Open `http://127.0.0.1:5000`. The initial patient ID is `patient-001`.
2. Enter a patient ID and select **Open** to load that journal.
3. Describe a symptom, choose severity from 1 to 10, and optionally enter an
   earlier observation time in your local timezone. Leave the time blank to use now.
4. Select **Save check-in**. A confirmed save clears the form and refreshes the
   history and summary. The table remains ordered oldest first.
5. Use **Clear** to discard a draft, or **Refresh** to reload the current journal.

Blank or whitespace-only descriptions and future observation times are rejected.
The server validates every submission as well. While saving, form and patient
controls are disabled to prevent overlapping submissions or patient changes.

A failed submission displays feedback and keeps all draft fields. If the response
is uncertain, use the journal's **Refresh** button to check whether the entry was
saved before trying again. A confirmed save followed by a failed refresh is
reported as saved, with a request to refresh. Requests are never retried
automatically.

Save or clear an unfinished draft before switching to another patient's journal.
Drafts remain in memory while the page is open; reloading or closing the browser
page discards an unsaved draft. A patient with no entries sees an empty state.
Loading failures display feedback and allow recovery using Refresh.

The overview shows total entries, average severity across the last 30 UTC days,
and the latest observation date. Table dates and times use the browser's local
timezone, displayed below the table. On narrow screens, the table scrolls
horizontally within its panel. Keyboard users can focus that panel to scroll it.
Descriptions are rendered as plain text.

The **Your last 30 days** chart shows one dot per recorded UTC day, at that
day's average severity on the 1-10 scale. Solid lines connect consecutive recorded
days; dashed lines bridge days without entries. Missing days have no plotted
value. Hover over a dot for its date, average, and entry count, or expand
**View daily averages** for the same values in a keyboard-accessible table.
The table lists recorded days only. The chart updates after a confirmed save and
shows explicit loading, empty, and failure states.

Browser checks with Microsoft Edge passed for journal loading, ordering,
patient switching, empty states, safe text rendering, and mobile layouts at
1440, 390, and 320 pixels. Form checks covered valid saves, invalid inputs,
request locking, historical ordering, network and HTTP failures, draft
preservation, and recovery. Chart checks compared plotted positions, point
labels, daily table values, and counts with the API; they also covered missing
days, single-day and older histories, refresh after saving, and error recovery.
Desktop and mobile screenshots were visually inspected. Checks used a separate
temporary database. The reusable browser regression suite is introduced in
checkpoint 9.

## Submit a symptom entry

`POST /api/logs` accepts a JSON object. With the server running, open a second
PowerShell terminal:

```powershell
$entry = @{
    patient_id = "patient-001"
    description = "Mild headache after lunch"
    severity = 3
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/logs" `
    -Method Post -ContentType "application/json" -Body $entry
```

A successful request returns HTTP **201** and JSON in this shape (the ID and
timestamp are generated for the actual entry):

```json
{
  "message": "Symptom entry saved.",
  "log": {
    "id": 1,
    "patient_id": "patient-001",
    "description": "Mild headache after lunch",
    "severity": 3,
    "timestamp": "2026-12-17T09:00:00.000000Z"
  }
}
```

| Field | Rule |
| --- | --- |
| `patient_id` | Required string; 1-64 letters, numbers, hyphens, or underscores; case-sensitive |
| `description` | Required string; 1-1,000 characters after trimming whitespace |
| `severity` | Required JSON integer from 1 to 10; strings, decimals, and booleans are rejected |
| `timestamp` | Optional ISO 8601 date-time with a timezone, such as `2025-12-01T15:30:00+05:30`; must not be in the future |

Surrounding whitespace is trimmed from patient IDs and descriptions. Omit
`timestamp` to use the server's current UTC time. Supplied timestamps are
normalized to UTC before storage.

| HTTP status | Meaning |
| --- | --- |
| 201 | Entry committed successfully |
| 400 | Invalid fields or malformed JSON |
| 405 | This URL was called with an unsupported HTTP method |
| 413 | Request body exceeds the 16 KB limit |
| 415 | Request is not JSON |
| 503 | Database operation failed; a safe error is returned |

Errors use an `error` field. For example, severity 11 returns HTTP 400:

```json
{"error": "Severity must be a whole number from 1 to 10."}
```

Invalid submissions do not write any entries. Inserts use bound SQL parameters
and a transaction; the success response is sent only after the write commits.

## Retrieve patient history

`GET /api/patients/<patient_id>/logs` returns all entries for that patient in
ascending timestamp order. With the server running:

```powershell
$history = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/patients/patient-001/logs"
$history.logs | Format-Table timestamp, description, severity
```

A successful request returns HTTP **200**:

```json
{
  "patient_id": "patient-001",
  "logs": [
    {
      "id": 1,
      "patient_id": "patient-001",
      "description": "Mild headache after lunch",
      "severity": 3,
      "timestamp": "2026-12-17T09:00:00.000000Z"
    }
  ]
}
```

- Results contain only the requested patient's entries. Patient IDs are case-sensitive.
- The oldest entry comes first; the newest appears at the bottom.
- UTC normalization makes different timezone offsets sort by actual observation time.
- Entries may share a timestamp. Their IDs break ties in insertion order.
- A valid patient ID with no entries returns `{"patient_id": "new-patient", "logs": []}`.
- An invalid ID returns HTTP 400 with a JSON error. A database failure returns 503.

The retrieval query uses a bound patient ID parameter. The history integration
test submits five entries with distinct timestamps out of order, adds another
patient's entry, restarts the application, and verifies the complete sorted
response and patient filtering.

## Retrieve daily severity averages

`GET /api/patients/<patient_id>/trends` provides the data displayed in the chart:

```powershell
$trend = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/patients/patient-001/trends"
$trend.days | Format-Table date, average_severity, count
```

The response is HTTP 200 with these fields:

| Field | Meaning |
| --- | --- |
| `patient_id` | The requested patient ID |
| `timezone` | `UTC`, the timezone used to group entries into days |
| `days` | Exactly 30 objects, ordered from earliest date to today |
| `count` | Total number of entries inside the 30-day window |
| `average_severity` | Average across those entries, rounded to two decimals; `null` if empty |

Each object in `days` has this shape:

```json
{"date": "2026-12-17", "average_severity": 5.0, "count": 2}
```

The window covers today and the preceding 29 **UTC calendar dates**. Its start is
inclusive midnight on the first date; its end is exclusive midnight after today.
Only the requested patient's entries within this window are included.

A daily average is the sum of that day's severities divided by its entry count.
For example, severities 2 and 8 on one day produce an average of 5. Days without
entries have `average_severity: null` and `count: 0`. The chart leaves these days without a plotted value. The overall average uses total severity divided by total entries,
so days with more entries contribute proportionally. Averages are rounded only
when building the response.

An unknown valid patient ID returns 30 empty days with count 0 and a null overall
average. Invalid IDs return HTTP 400; database failures return HTTP 503 with a
safe JSON error. The browser renders these daily values directly using SVG.

## Database design

- `app.py`: `create_app()` configures Flask, initializes storage, and registers
  submission, history, and trends routes plus JSON error handlers. Tests use a
  separate database.
- `validation.py`: validates and normalizes request fields before any writes.
- `schema.sql`: one `symptom_logs` table with an integer primary key, patient ID,
  description, severity, and timestamp. `NOT NULL` and `CHECK` constraints protect
  required fields, description length, and severity. An index on patient ID,
  timestamp, and ID supports ordered patient history.
- `db.py`: opens one SQLite connection per application context and closes it
  automatically at teardown. Flask creates that context for each request.
  Schema initialization uses `IF NOT EXISTS` and preserves existing entries.
  Storage helpers insert entries atomically, retrieve ordered patient history,
  and calculate daily averages using SQLite aggregation.
- `tests/`: pytest fixtures create isolated databases and verify storage behavior.

Timestamps use fixed-width UTC ISO 8601 text, for example
`2026-12-17T09:00:00.000000Z`, so text sorting is chronological. The timestamp
helper requires timezone-aware values. The API validates and normalizes inputs
before writing them; database constraints provide an additional layer of
protection. Schema migrations would be needed if the table structure changes
after release; `IF NOT EXISTS` only initializes missing objects.

## Interface files

- `templates/index.html`: semantic page structure, patient selector, symptom
  form, summary, chart, daily averages table, status feedback, and history.
- `static/styles.css`: local typography, neutral colours, plum accents, focus
  indicators, and responsive layouts.
- `static/app.js`: submits validated forms, fetches history and summaries,
  draws the SVG chart, renders patient text safely, and manages drafts and
  request states. No charting library is needed for this small 30-day plot.
- `static/favicon.svg`: local brand icon.

## Repository conventions

- Make one focused commit per implementation checkpoint and validate its changes.
- Keep request handling, database operations, and browser code in separate files.
- Pin direct dependencies; separate application and test dependencies.
- Keep secrets, local journals, virtual environments, and generated reports out of Git.
- Use consistent indentation, UTF-8, and LF line endings.

## AI usage

OpenAI Codex was used for planning, repository configuration, the Flask
application factory, SQLite storage, JSON APIs, input validation, the journal
interface, symptom form, SVG chart, automated tests, and documentation. During
assisted development, all 93 backend tests passed. Browser checks verified
submissions, invalid inputs, network/server failures, drafts, patient switching,
ordering, recovery, and responsive layouts. Chart points and the daily averages
table were compared with API values; empty, single-day, missing-day, and older
histories were checked. Screenshots and staged Git contents were inspected.
No personal manual review by the submitter is claimed here. This section will
be updated as implementation and verification progress.
