# API reference

Base URL: `http://127.0.0.1:5000`. All API request/response bodies use JSON.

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
| 500 | Unexpected server error; internal details are omitted |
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
entries have `average_severity: null` and `count: 0`. The chart leaves these days without a plotted value. The overall average uses
total severity divided by total entries,
so days with more entries contribute proportionally. Averages are rounded only
when building the response.

An unknown valid patient ID returns 30 empty days with count 0 and a null overall
average. Invalid IDs return HTTP 400; database failures return HTTP 503 with a
safe JSON error. The browser renders these daily values directly using SVG.
