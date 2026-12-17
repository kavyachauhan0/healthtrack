# Build checkpoints

Each checkpoint has one focused commit. Finish, verify, and push that checkpoint
before starting the next. Commit dates reflect actual work; spacing is defined by
the implementation checkpoints rather than manufactured timestamps or file counts.

| # | Commit scope | Verification before push | Status |
| --- | --- | --- | --- |
| 1 | Project foundation: dependencies, editor settings, ignored files, and initial README | Parse configuration, check dependency versions, and inspect Git contents | Complete |
| 2 | SQLite schema, application factory, and connection lifecycle | 22 database tests passed, including persistence and rollback checks | Complete |
| 3 | Create symptom entry API and input validation | 44 API tests passed; 66 tests passed overall | Complete |
| 4 | Patient history API with chronological ordering | 13 history tests passed; 79 tests passed overall | Complete |
| 5 | Thirty-day daily average API | 14 trends tests passed; 93 tests passed overall | Complete |
| 6 | Responsive journal layout, patient selection, and history table | 93 backend tests passed; Edge browser checks and desktop/mobile visual inspection passed | Complete |
| 7 | Symptom form, submission feedback, and draft preservation | 93 backend tests passed; Edge form, failure recovery, and mobile checks passed | Complete |
| 8 | Severity line chart and accessible daily averages table | 93 backend tests passed; chart/API value comparisons and responsive browser checks passed | Complete |
| 9 | Browser regression tests and security hardening | 99 Python tests and 15 browser tests passed locally; CI configured | Complete |
| 10 | Final README, API examples, decisions, AI disclosure, and demo guide | Fresh install and demo commands verified; 102 Python and 15 browser tests passed; requirements reviewed | Complete |

## Definition of done

- All three mandatory API/database requirements work and are tested.
- The input form, ascending history table, submission errors, and 30-day chart work.
- The repository contains source and instructions, with no secrets or patient databases.
- Documentation reports actual verification and AI assistance accurately.
- The presenter can explain the main request, storage, and visualization paths.

## Final verification

- Installed the declared Python dependencies into a fresh isolated virtual environment.
- Ran all 102 Python tests successfully in that environment.
- Seeded nine fictional logs, repeated the command without changes, rendered the
  page, and retrieved the sample history.
- Ran all 15 browser tests successfully using the real demo command as the fixture.
- Executed the recording guide's invalid-input PowerShell commands against a
  running server: both returned HTTP 400 with the expected JSON errors.
- Checked local documentation links, tracked file exclusions, and repository visibility.
- Confirmed hosted CI passed for checkpoint 9. The final push must trigger its own run.
- Recording, personal rehearsal, the final push, and portal submission remain user actions.
