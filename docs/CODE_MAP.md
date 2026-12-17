# Code revision notes

Start with this path:

```text
Form -> POST /api/logs -> validate_entry -> insert_log -> SQLite commit -> HTTP 201
Refresh -> GET history + GET trends -> renderHistory + renderChart
```

## The main files

| Open this | Understand this |
| --- | --- |
| `schema.sql` | One row per observation: patient ID, description, severity, and UTC timestamp. Database constraints and a patient/timestamp index. |
| `app.py`, `create_app()` | Configures Flask, initializes storage, registers routes and the optional demo command. Tests pass a separate database path. |
| `validation.py`, `validate_entry()` | Trims strings, checks ID/description and integer severity, accepts optional historical timestamps, rejects future times, returns normalized data. |
| `db.py`, `insert_log()` | Uses `?` parameters and a transaction. HTTP success comes after commit. |
| `db.py`, `get_logs()` | `WHERE patient_id = ? ORDER BY timestamp ASC, id ASC`. Filters one journal and provides stable ordering. |
| `db.py`, `get_trends()` | Restricts to 30 UTC dates, groups by date, calculates averages/counts, and fills missing dates with null. |
| `static/app.js`, submit handler | Validates, locks controls, sends JSON, clears only after success, refreshes history/chart, preserves failed drafts. |
| `static/app.js`, `renderChart()` | Converts day positions and average severity into SVG coordinates; exact values also appear in a table. |

## Decisions you should be able to explain

- **Why Flask?** Three small API routes plus a page fit one simple server.
- **Why SQLite?** Persistent storage with no service setup; appropriate for a local exercise.
- **Why no ORM?** One table and a few short queries are clearer here as direct SQL.
- **Why validate on the server too?** Someone can bypass browser controls and call the API directly.
- **Why reject booleans as severity?** Python considers `bool` an `int` subclass; JSON true is not a symptom score.
- **Why UTC?** Different input offsets become comparable and sort by actual time.
- **What does 30 days mean?** Today and 29 preceding UTC calendar dates, with explicit start/end boundaries.
- **How is an average calculated?** Sum severity / entry count. Two entries of 2 and 8 on one day give 5.
- **Why null for missing dates?** No observation is different from severity zero, which is outside the scale.
- **How are tied timestamps ordered?** Increasing row ID; separate observations may have the same time.
- **Why keep failed drafts?** Patients should not lose typed observations when the connection fails.
- **Why avoid automatic POST retries?** A missing response can follow a committed write. The UI asks the patient to refresh and check first.
- **Where are tests isolated?** pytest uses temporary databases; Playwright starts a separate app and disposable database on port 5056.
- **What is not production-ready?** A patient ID is not authentication. Real clinical use would need access controls, privacy requirements, migrations, and operational work.

## A 90-second code walkthrough

1. Show `schema.sql`: fields, severity constraint, and index (15 seconds).
2. Show the POST route in `app.py` and `validate_entry()` (25 seconds).
3. Show `insert_log()`, then the ordered history query in `db.py` (20 seconds).
4. Show daily grouping in `get_trends()` and missing-day nulls (15 seconds).
5. Show the browser submit handler's success/catch branches and the chart renderer
   (15-30 seconds).

Explain the intent in your own words. You do not need to read each line aloud.
