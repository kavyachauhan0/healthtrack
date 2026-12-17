# HealthTrack

A patient symptom journal for the AidenAI AI/ML Intern build round.
Patients will record symptoms, review their history, and view daily severity
averages over the last 30 days.

## Current checkpoint

**1 of 10 — project foundation.** This commit establishes the development
environment and repository conventions. The application is implemented in the
following checkpoints; there is no server to start at this stage.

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
The app will create its local SQLite database automatically once the database
module is added. Application run and test commands will accompany their modules.

## Repository conventions

- Make one focused commit per implementation checkpoint and validate its changes.
- Keep request handling, database operations, and browser code in separate files.
- Pin direct dependencies; separate application and test dependencies.
- Keep secrets, local journals, virtual environments, and generated reports out of Git.
- Use consistent indentation, UTF-8, and LF line endings.

## AI usage

OpenAI Codex was used to plan the implementation and create this checkpoint's
repository configuration and documentation. Configuration syntax, installed
dependency versions, ignored files, and the commit contents were checked during
assisted development. This section will be expanded as implementation and
verification progress. No personal manual review by the submitter is claimed here.
