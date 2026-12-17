# HealthTrack

A patient symptom journal for the AidenAI AI/ML Intern build round.
Patients will record symptoms, review their history, and view daily severity
averages over the last 30 days.

## Current checkpoint

**3 of 10 - validated symptom submission API.** `POST /api/logs` now
validates and saves entries with clear JSON success and error responses. The
patient history endpoint and browser interface arrive in later checkpoints.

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
`instance/healthtrack.sqlite3` automatically. At checkpoint 3, the submission
API is available, but the browser interface has not been added yet; visiting `/`
still returns 404. Use the API example below to submit an entry.

Run the current automated tests in another terminal:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The suite has **66 passing tests**: 22 database tests and 44 submission API
tests. It checks persistence across app instances, safe schema reinitialization,
constraints, rollback, connection cleanup, valid submissions, missing fields,
blank descriptions, severity types and boundaries, timestamps, malformed JSON,
request size limits, and safe database error responses. Tests use disposable
SQLite files and never read or modify the local patient journal.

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

## Database design

- `app.py`: `create_app()` configures Flask, initializes storage, and registers
  the submission route and JSON error handlers. Tests can use a separate database.
- `validation.py`: validates and normalizes request fields before any writes.
- `schema.sql`: one `symptom_logs` table with an integer primary key, patient ID,
  description, severity, and timestamp. `NOT NULL` and `CHECK` constraints protect
  required fields, description length, and severity. An index on patient ID,
  timestamp, and ID supports ordered patient history.
- `db.py`: opens one SQLite connection per application context and closes it
  automatically at teardown. Flask creates that context for each request.
  Schema initialization uses `IF NOT EXISTS` and preserves existing entries.
- `tests/`: pytest fixtures create isolated databases and verify storage behavior.

Timestamps use fixed-width UTC ISO 8601 text, for example
`2026-12-17T09:00:00.000000Z`, so text sorting is chronological. The timestamp
helper requires timezone-aware values. The API validates and normalizes inputs
before writing them; database constraints provide an additional layer of protection. Schema migrations would be needed if the table structure
changes after release; `IF NOT EXISTS` only initializes missing objects.

## Repository conventions

- Make one focused commit per implementation checkpoint and validate its changes.
- Keep request handling, database operations, and browser code in separate files.
- Pin direct dependencies; separate application and test dependencies.
- Keep secrets, local journals, virtual environments, and generated reports out of Git.
- Use consistent indentation, UTF-8, and LF line endings.

## AI usage

OpenAI Codex was used for planning, repository configuration, the Flask
application factory, SQLite storage, submission API, input validation, automated
tests, and documentation. During assisted development, all 66 tests were executed
successfully, covering persistence, rollback, invalid requests, timestamp
normalization, parameterized storage, and database error responses. Staged Git
contents were also inspected. No personal manual review by the submitter is
claimed here. This section will be updated as implementation and verification
progress.
