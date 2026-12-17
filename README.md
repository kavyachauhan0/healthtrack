# HealthTrack

A patient symptom journal for the AidenAI AI/ML Intern build round.
Patients will record symptoms, review their history, and view daily severity
averages over the last 30 days.

## Current checkpoint

**2 of 10 - database foundation.** The Flask application factory now creates
and opens a persistent SQLite journal. Database constraints and lifecycle tests
are implemented. The symptom API and interface arrive in subsequent checkpoints.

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
`instance/healthtrack.sqlite3` automatically. At checkpoint 2, no HTTP routes or
interface are registered yet, so visiting `/` returns 404. Starting the app
initializes storage; the next checkpoints add the API and interface.

Run the current automated tests in another terminal:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The database suite has **22 passing tests**. It checks persistence of five
uniquely timestamped entries across app instances, safe schema reinitialization,
invalid records, severity boundaries, transaction rollback, database isolation,
connection cleanup, and UTC timestamp normalization. Tests use disposable SQLite
files and never read or modify the local patient journal.

## Database design

- `app.py`: `create_app()` configures Flask and initializes storage. Tests can
  provide a different database path without changing application code.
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
helper requires timezone-aware values. The upcoming API will validate and
normalize inputs before writing them; the database constraints are an additional
layer of protection. Schema migrations would be needed if the table structure
changes after release; `IF NOT EXISTS` only initializes missing objects.

## Repository conventions

- Make one focused commit per implementation checkpoint and validate its changes.
- Keep request handling, database operations, and browser code in separate files.
- Pin direct dependencies; separate application and test dependencies.
- Keep secrets, local journals, virtual environments, and generated reports out of Git.
- Use consistent indentation, UTF-8, and LF line endings.

## AI usage

OpenAI Codex was used for project planning, repository configuration, the Flask
application factory, SQLite schema and connection handling, automated database
tests, and documentation. During assisted development, all 22 database tests
were executed successfully, including persistence, rollback, and constraint
checks. Configuration and staged Git contents were also inspected. No personal
manual review by the submitter is claimed here. This section will be updated as
implementation and verification progress.
