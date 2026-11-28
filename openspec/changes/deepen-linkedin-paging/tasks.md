## 0. Approval and study

- [ ] 0.1 Owner approves the proposal and its study plan before any request to LinkedIn
- [ ] 0.2 Study (search pages only, logged out, ≥10 s apart, stop at the first throttle): depth and end of results for two titles in Peru with `f_TPR=r604800`; findings into `design.md`
- [ ] 0.3 Owner approves the design (D1 cap value, D2 budget, D3 re-read on resume) before section 1

## 1. Reader

- [ ] 1.1 `readers/linkedin.py`: page until a short or empty page, under the safety cap from the provider file
- [ ] 1.2 Time budget per call checked before each search page; `more` and `cap_reached` in the summary; title marked done only when `more` is false
- [ ] 1.3 Resume (after `more: true` or a cool-down) as decided in D3
- [ ] 1.4 Tests with the fake fetcher and clock: deep paging to a short page; empty page ends; cap reached; budget ends a call with `more: true` and the next call goes on from the right page; nothing opened twice across calls; throttle and cool-down resume; pacing across calls

## 2. Provider file, skill, changelog

- [ ] 2.1 `providers/linkedin.md`: front matter cap, recipe (call again while `more` is true), "What the reader does", "Limits and etiquette" (deeper paging, more throttle risk), "Known pitfalls" (relevance order no longer hides postings); `last_verified`
- [ ] 2.2 `.claude/skills/job-search/SKILL.md` if its LinkedIn wording assumes one call per title
- [ ] 2.3 `CHANGELOG.md` entry
- [ ] 2.4 `uv run ruff check .` and `uv run pytest`; `openspec validate deepen-linkedin-paging --strict`

## 3. Close

- [ ] 3.1 `/opsx:verify`, `/opsx:archive`, commit, merge into `main`, push
