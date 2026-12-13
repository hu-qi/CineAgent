# Acceptance matrix

Status at initial delivery: development implementation, not final DoD. Tests added, not asserted passing until CI or local execution evidence exists.

| Requirement | Status |
|---|---|
| Two separate product routes / UI | Implemented, browser validation pending |
| Structured Film IR, timeline validation, editable shots | Implemented, tests included |
| Actual ReActAgent / LocalFunction adapter | Code implemented from public SDK example, live verification blocked |
| Native skill registration / session / workflow | Not implemented; scoped registry tool instead |
| Scenario skills | 8 authored SKILL.md files; broader catalog incomplete |
| Xing and Seedance real API | Adapters implemented against public docs; credentials and live test missing |
| Mock video | FFmpeg-generated, explicit watermark, not AI output |
| Budget / approval / idempotency | Per project, plan hash and single-process locking; no global quota |
| Versions / selected-shot revisions / cached segments | Implemented; revision is scoped instruction injection, not semantic Agent revision |
| Persistent state and SSE | Implemented; interrupted generation stops for reconciliation; no resume/cancel API |
| Postcard | Page layout, recipient, message, sender, original MP4, local capability link; no burned-in MP4 text |
| SQS | Technical checks only; visual scoring and keyframe analysis not implemented |
| React/Vite, pnpm, SQLAlchemy | Deferred; native JS + sqlite3 chosen for offline runability |
| Playwright, screenshots, full failure tests | E2E test definition included; actual browser/visual verification pending |
| Reference upload, audio synthesis | Not implemented |
| Actual sample videos / contest submission | Not done |

Remaining P0: install pinned SDK, verify real native skills and tools, run both real model flows, verify UI in browsers, implement semantic revision, confirm official contest submission requirements. Do not represent this build as final.
