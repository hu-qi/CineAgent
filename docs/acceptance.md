# Acceptance matrix

Status: development implementation, not final DoD. Baseline commit 0d270299e6d1d64c4d7e816b97272035d7b47791 passed 8 offline tests (1 live test skipped) in [GitHub Actions](https://github.com/hu-qi/CineAgent/actions/runs/49073806084). Local matching Git blob tests also passed. Current changes require fresh CI.

| Requirement | Status |
|---|---|
| Two separate product routes / UI | Implemented, browser validation pending |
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
| Playwright, screenshots, full failure tests | E2E configured in CI; local browser blocked by administrator; results pending actual CI |
| Reference upload, audio synthesis | Not implemented |
| Actual sample videos / contest submission | Not done |

Remaining P0: install pinned SDK, verify real native skills and tools, run both real model flows, verify UI in browsers, verify semantic revision, confirm official contest submission requirements. Do not represent this build as final.
