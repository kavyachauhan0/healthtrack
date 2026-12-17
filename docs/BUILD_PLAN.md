# Build checkpoints

Each checkpoint has one focused commit. Finish, verify, and push that checkpoint
before starting the next. Commit dates reflect actual work; spacing is defined by
the implementation checkpoints rather than manufactured timestamps or file counts.

| # | Commit scope | Verification before push | Status |
| --- | --- | --- | --- |
| 1 | Project foundation: dependencies, editor settings, ignored files, and initial README | Parse configuration, check dependency versions, and inspect Git contents | Complete |
| 2 | SQLite schema, application factory, and connection lifecycle | 22 database tests passed, including persistence and rollback checks | Complete |
| 3 | Create symptom entry API and input validation | Valid entry, blank text, invalid severity, and malformed input tests | Pending |
| 4 | Patient history API with chronological ordering | Five distinct timestamps, patient filtering, and ordering tests | Pending |
| 5 | Thirty-day daily average API | Boundary dates, multiple entries per day, and missing-day tests | Pending |
| 6 | Responsive journal layout, patient selection, and history table | Browser check of populated and empty journals | Pending |
| 7 | Symptom form, submission feedback, and draft preservation | Successful save, invalid inputs, and failed submission checks | Pending |
| 8 | Severity line chart and accessible daily averages table | Compare chart values with API output; check mobile layout | Pending |
| 9 | Browser regression tests and security hardening | Full API and browser suites, safe text rendering, and error recovery | Pending |
| 10 | Final README, API examples, decisions, AI disclosure, and demo guide | Reproduce setup instructions and review every assessment requirement | Pending |

## Definition of done

- All three mandatory API/database requirements work and are tested.
- The input form, ascending history table, submission errors, and 30-day chart work.
- The repository contains source and instructions, with no secrets or patient databases.
- Documentation reports actual verification and AI assistance accurately.
- The presenter can explain the main request, storage, and visualization paths.
