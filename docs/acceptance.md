# Acceptance matrix

Status: development implementation, not final DoD. Baseline commit 0d270299e6d1d64c4d7e816b97272035d7b47791 passed 8 offline tests (1 live test skipped) in [GitHub Actions](https://github.com/hu-qi/CineAgent/actions/runs/49073806084). Local matching Git blob tests also passed. Second commit dd4e1b75bc6c951865e47c866165cce30e2de4dc passed 10 Python tests and 2 Playwright tests in [CI](https://github.com/hu-qi/CineAgent/actions/runs/49074426056); [screenshots](https://github.com/hu-qi/CineAgent/actions/runs/49074426056/artifacts/16659751276). Third commit a4b81b03819e7b3df53acb47efd1594470bf5619 passed offline CI but native SDK smoke failed because SysOperation was not initialized ([log](https://github.com/hu-qi/CineAgent/actions/runs/49074543111)). Fix 6ea443558c42b939e095bf07f9d634852ac14a5f initializes SysOperation without exposing general shell or file tools; retest required. No real paid generation was performed.

| Requirement | Status |
|---|---|
| Two separate product routes / UI | Implemented, automated browser flows passed; manual design review pending |
| Structured Film IR, timeline validation, editable shots | Implemented, tests included |
| Actual ReActAgent / LocalFunction adapter | Code implemented from public SDK example, live verification blocked |
| Native skill registration / session / workflow | register_skill and conversation_id called in adapter, not live-verified; scoped tool access; application state machine |
| Scenario skills | 13 authored SKILL.md files; broader catalog incomplete |
| Xing and Seedance real API | Adapters implemented against public docs; credentials and live test missing |
| Mock video | FFmpeg-generated, explicit watermark, not AI output |
| Budget / approval / idempotency | Per project, plan hash and single-process locking; no global quota |
| Versions / selected-shot revisions / cached segments | Implemented; demo revision is scoped instruction injection; real mode validates semantic Agent revision against locks, pending live validation |
| Persistent state and SSE | Implemented; interrupted generation stops for reconciliation; known ID resume and local-only cancel implemented; unknown submission IDs require manual reconciliation |
| Postcard | Page layout, recipient, message, sender, original MP4, read-only local capability link; no burned-in MP4 text |
| SQS | Technical checks only; visual scoring and keyframe analysis not implemented |
| React/Vite, pnpm, SQLAlchemy | Deferred; native JS + sqlite3 chosen for offline runability |
| Playwright, screenshots, full failure tests | 2 Playwright E2E tests passed in CI; screenshots uploaded; full failure matrix and manual visual review pending |
| Reference upload, audio synthesis | Not implemented |
| Actual sample videos / contest submission | Not done |

Remaining P0: install pinned SDK, verify real native skills and tools, run both real model flows, complete manual visual review, verify semantic revision, confirm official contest submission requirements. Do not represent this build as final.
