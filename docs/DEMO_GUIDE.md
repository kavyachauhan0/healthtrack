# Recording guide

Aim for **7-8 minutes**, below the **10-minute / 250 MB** limit. Share your screen,
keep your webcam on, and narrate the work yourself. Use this as a rehearsal outline,
then explain it naturally in your own words.

## Prepare before recording

- Complete the README setup, run `seed-demo`, and start Flask.
- Open the app and select `demo-patient`. Keep a second terminal ready.
- Open `schema.sql`, `app.py`, `validation.py`, `db.py`, and `static/app.js` in your editor.
- Review [CODE_MAP.md](CODE_MAP.md), especially the save path. Optionally run the
  tests before recording; running pytest live is not required by the video brief.
- Open the repository's Actions tab and check that the latest push passed.
- Check microphone, screen-share selection, webcam, and recording permissions.
- Practice the server-stop/restart failure demo once before recording.

Sample-data command, run from the repository directory:

```powershell
.\.venv\Scripts\python.exe -m flask --app app seed-demo
```

Rerunning preserves an existing demo journal. The nine seeded observations have
unique timestamps. Yesterday's two UTC observations have severity 3 and 1, giving
a daily average of 2. The initial 30-day overall average is 3.67, shown as 3.7 in
the summary. Rehearsal entries will naturally change the journal and its averages.

## Suggested recording order

| Time | Show | Explain |
| --- | --- | --- |
| 0:00-0:25 | App homepage | HealthTrack is a patient symptom journal built with Flask, SQLite, and plain JavaScript. |
| 0:25-1:15 | Open `demo-patient`; history and header | One patient's entries include descriptions, severity, and timestamps; the table is oldest first with more than five distinct observations. |
| 1:15-2:00 | Add a symptom, severity 4, blank time | A confirmed save persists the entry, refreshes the summary/chart, and puts the latest observation at the bottom. |
| 2:00-2:50 | Blank description; API validation commands below | Browser checks help users; server checks reject invalid requests independently, including severity 11. |
| 2:50-3:40 | Chart and View daily averages | One point per recorded UTC date; multiple entries are averaged; missing days have no value. Exact values/counts are accessible in a table. |
| 3:40-4:40 | Failed save and recovery | Stop Flask, attempt a save, show the error and retained draft, restart Flask, refresh/check, and save successfully. |
| 4:40-5:05 | Switch to a fresh ID, then return | Histories stay separate and empty journals have a clear state. Clear or save any draft before switching. |
| 5:05-5:35 | Optional: pre-run test result / Actions | Briefly mention automated coverage, or use this time to explain the main workflow. Live test execution is optional. |
| 5:35-7:25 | Main code | Use the brief walkthrough below; explain why the structure fits this small app. |
| 7:25-7:45 | README AI usage and scope | Disclose Codex assistance, say what you personally checked, and explain that auth/deployment were outside the brief. |

If time is tight, keep the narration concise and spend the required 1-2 minutes
on the main code. Every required behavior should be visible or backed by the
API/test demonstration.

## Demonstrate API validation

With Flask running on port 5000, paste this into the second PowerShell terminal.
It submits invalid entries only and should print HTTP 400 with a useful error
for both empty description and severity 11:

```powershell
$invalidEntries = @(
    @{ patient_id = "demo-patient"; description = ""; severity = 3 },
    @{ patient_id = "demo-patient"; description = "Headache"; severity = 11 }
)
foreach ($entry in $invalidEntries) {
    try {
        Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/logs" -Method Post -ContentType "application/json" -Body ($entry | ConvertTo-Json)
    } catch {
        Write-Output ([int]$_.Exception.Response.StatusCode)
        Write-Output $_.ErrorDetails.Message
    }
}
```

You can also show stored data directly:

```powershell
$history = Invoke-RestMethod "http://127.0.0.1:5000/api/patients/demo-patient/logs"
$history.logs | Format-Table timestamp, description, severity
```

## Demonstrate a submission failure

1. Keep the browser page open. Stop Flask with Ctrl+C in its terminal.
2. Type a draft in the form and select Save check-in.
3. Show the connection error and that the description/severity remain filled in.
4. Restart Flask with the same command. Keep the browser page open to retain the draft.
5. Select the app's Refresh button to check the journal, then save the draft.

```powershell
.\.venv\Scripts\python.exe -m flask --app app run
```

Use the matching URL/port if you chose a different port. Do not reload the browser
during this demonstration: unsaved drafts are held in page memory.

## Main code: about 1-2 minutes

- **`schema.sql`:** one observation per row, required fields, severity constraint,
  and a patient/timestamp index.
- **`app.py` and `validation.py`:** the POST route parses JSON and validates before
  writing; whitespace, integer severity, and optional timestamps are handled.
- **`db.py`:** parameterized insert plus transaction; patient-filtered history
  ordered by timestamp and ID; daily aggregation across 30 UTC dates.
- **`static/app.js`:** the form sends JSON, disables overlapping actions, keeps
  drafts on failure, and updates the table and small SVG chart after success.

A simple explanation of the save path:

> The browser sends the patient ID, description, and severity to Flask. The server
> checks them and creates or normalizes a UTC timestamp. SQLite commits the entry
> in a transaction. Only then does the API return success. The browser reloads
> history and daily averages, so the table and chart reflect stored data.

## Personal checklist before submission

- [ ] I ran the app locally and understand the save/retrieval/average paths.
- [ ] I tried invalid description and severity inputs and checked the errors.
- [ ] I tried a failed save, confirmed the draft remained, and recovered.
- [ ] I reviewed the README AI usage disclosure and added any personal changes/checks accurately.
- [ ] I pushed all implementation and follow-up commits and checked the latest Actions run.
- [ ] I checked that the repository opens publicly and contains no local database or secrets.
- [ ] My recording shows the running app, my narration, webcam, and 1-2 minute code walkthrough.
- [ ] The recording is at most 10 minutes and 250 MB.
- [ ] I submitted the repository URL and recording through the assessment portal.

Repository: https://github.com/kavyachauhan0/healthtrack

Submission deadline from the brief: **19 December 2026, 12:56 PM IST**.
