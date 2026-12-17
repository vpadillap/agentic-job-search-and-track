## 1. Reader

- [x] 1.1 Time limit per call, `more`, `cap_reached`
- [x] 1.2 A call cut off is undone by the next one; the lock is renewed
- [x] 1.3 Tests: several calls, page limit, pacing across calls, calls cut off

## 2. Texts

- [x] 2.1 `providers/linkedin.md`, the job-search skill, `CHANGELOG.md`

## 3. Wrap-up

- [x] 3.1 A real title, logged out (2026-12-17): LinkedIn throttled before the 3 minutes were spent, so reading in parts is proved only by tests with a fake clock; see the design
- [x] 3.2 `ruff check .`, `pytest`, `openspec validate deepen-linkedin-paging --strict`
