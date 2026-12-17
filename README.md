# HealthTrack

A minimal symptom journal built for the AidenAI AI/ML Intern build round.
Patients can record symptoms, review their history, and bring a 30-day severity
chart to a healthcare appointment.

Python 3.11+ (verified on 3.13), Flask, SQLite, and plain HTML/CSS/JavaScript.
No API keys, Groq/Gemini services, database server, or frontend build step.

## Quick start on Windows

Clone [the repository](https://github.com/kavyachauhan0/healthtrack), or open your
existing checkout. Run the following in PowerShell **from the repository folder**:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe -m flask --app app run
```

Open **http://127.0.0.1:5000**, enter **`demo-patient`**, and select **Open**.
The optional seed adds nine fictional entries with unique timestamps across
30 days. Two entries share a UTC date, so their daily average is visible. Reruns
preserve an existing `demo-patient` journal. For an empty journal, choose a new ID.

The app creates `instance/healthtrack.sqlite3` automatically and preserves entries
across restarts. Using the virtual environment's Python directly avoids an
activation step or PowerShell execution-policy changes. Initial package setup
needs internet; application assets and data are served locally afterward.

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` in the commands.
To install only application dependencies, use `requirements.txt` instead.

## Using the app

1. Open a journal using a patient ID: letters, numbers, hyphens, or underscores.
2. Describe a symptom, choose severity from 1 to 10, and select **Save check-in**.
3. Optionally enter an earlier observation time in your local timezone. Blank means now.
4. Review the table, ordered oldest first. The latest observation appears at the bottom.
5. Expand **View daily averages** for exact chart values and entry counts.
6. Use the header's **Dark mode / Light mode** button to change appearance. The
   preference is remembered in browser storage when available.

A failed save keeps all draft fields. If the response is uncertain, select the
journal's **Refresh** button to check whether it saved before retrying. A confirmed
save followed by a failed refresh is reported as saved. Requests are not retried
automatically. Save or clear a draft before switching patients. **Clear** discards
the draft; closing or reloading the page also discards unsaved text.

## Requirement coverage

| Brief requirement | Implementation and verification |
| --- | --- |
| Patient ID, description, severity, timestamp | SQLite schema; tests store/retrieve five unique timestamps across app restarts |
| Validated symptom submission | `POST /api/logs`; blank text, invalid severity/types, malformed JSON, and dates tested |
| Sorted patient history | `GET /api/patients/<patient_id>/logs`; patient filtering, UTC order, and ties tested |
| Form and history table | Responsive interface; browser tests save entries and verify display order |
| Submission failure feedback | Drafts survive network, timeout, and server failures; browser recovery tests |
| Last-30-day severity chart | Daily average SVG chart and accessible values table; averages and boundaries tested |

See [API examples and response formats](docs/API.md).

## Architecture and decisions

```text
Browser form -> Flask route -> validation -> SQLite transaction
Browser table/chart <- history + daily-average JSON <- SQLite queries
```

- **One Flask server:** serves the page, local assets, and JSON API; no CORS or
  separate frontend development server is needed.
- **SQLite and direct SQL:** a single small table suits the exercise. Bound
  parameters and transactions keep inserts safe and atomic. A patient/timestamp
  index supports ordered history. Connections close at request teardown.
- **Validation in both layers:** browser feedback is immediate; server validation
  remains authoritative. Required values, whitespace, lengths, severity types and
  limits, and timestamps are checked before writes. Database constraints add protection.
- **UTC timestamps:** stored in a fixed ISO 8601 format for correct chronological
  sorting. Tied timestamps use insertion ID as a stable secondary order.
- **Thirty UTC calendar dates:** today and the previous 29 dates. Daily averages
  use all entries that day; the overall average weights every entry equally.
  Missing days return `null`. Table times use the browser's labelled local timezone.
- **Small SVG chart:** plots API-provided daily averages without a chart library.
  Solid segments join consecutive days; dashed segments bridge missing days,
  which have no plotted value. An expandable table provides exact values.

## Source map

| File | Responsibility |
| --- | --- |
| `app.py` | Application factory, routes, JSON errors, and response headers |
| `validation.py` | Required field checks and UTC input normalization |
| `schema.sql`, `db.py` | Data model, connections, inserts, history, and daily aggregation |
| `demo.py` | Optional fictional sample journal |
| `templates/index.html`, `static/` | Interface, request states, safe text rendering, and SVG chart |
| `tests/` | Database/API/security/demo tests and browser regressions |

[Code walkthrough notes](docs/CODE_MAP.md) explain the main functions.

## Tests and verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**102 Python tests and 15 browser tests passed locally.** A fresh Python virtual
environment was installed from the declared requirements; its 102 tests, demo seed,
seed rerun, page render, and sample-history retrieval passed. Browser tests used
Microsoft Edge, isolated fictional data, and desktop/mobile layouts. The prior
checkpoint also passed hosted GitHub Actions; check the final run after pushing.

Optional browser tests need Node.js 20+:

```powershell
npm ci --ignore-scripts
npx playwright install chromium
npm run test:ui
```

On Windows, after `npm ci --ignore-scripts`, an installed Edge can replace the
Chromium download: set `$env:PLAYWRIGHT_CHANNEL = "msedge"`, then run
`npm run test:ui`. Playwright starts an isolated server on port 5056 and uses the
project's `.venv` Python when present. The normal app can remain on port 5000.
Failure screenshots and traces are ignored under `test-results/`.

[GitHub Actions](.github/workflows/tests.yml) runs Python and Chromium browser tests
on pushes to `main` and pull requests, using read-only repository permissions.

## Security, scope, and trade-offs

SQL uses bound parameters; descriptions render as text. Request bodies are limited
to 16 KB. Browser resource policies allow local assets and connections, block
framing/plugin objects, and disable MIME sniffing. Journal/API responses disable
caching. Error responses omit internal details. Secrets, databases, environments,
and generated reports are excluded from Git.

Patient IDs select journals and **do not authenticate users**. Authentication,
live deployment, and external health integrations were excluded by the brief.
This is a local assessment app with fictional records, not a clinical system or
diagnostic tool. SQLite and unpaginated history fit the small exercise; larger
multi-user use would need access controls and a different scaling plan.
`IF NOT EXISTS` initializes storage; future schema changes would need migrations.

## Demo and troubleshooting

Use the [7-8 minute recording guide](docs/DEMO_GUIDE.md) and
[short code revision notes](docs/CODE_MAP.md). The demo requires your own narration,
screen share, and webcam.

If port 5000 is busy, run `flask --app app run --port 5050` through the virtual
environment's Python and open `http://127.0.0.1:5050`. If saving cannot reach the
server, keep the page open, restart Flask, and use **Refresh**. A newly chosen
patient ID starts empty; use `demo-patient` after seeding for the sample history.

## AI usage

**OpenAI Codex provided substantial assistance** with architecture, application
code, validation and SQL, interface/CSS/SVG, tests, sample data, CI, documentation,
and demo preparation. Codex also implemented the requested light/dark appearance
toggle. No runtime AI service is used by the application.

Verification during assisted development included 102 Python tests, 15 browser
tests, a fresh-environment installation, persistence and rollback checks, UTC and
average calculations, failure recovery, responsive screenshots, and inspection of
Git contents. Browser validation, text encoding, styling, and non-JSON error
handling were corrected during verification. The hosted checkpoint-9 CI run was
also confirmed successful. The presenter must complete their own setup and
rehearsal checklist in the demo guide; these automated results do not claim that
personal review has already happened.
