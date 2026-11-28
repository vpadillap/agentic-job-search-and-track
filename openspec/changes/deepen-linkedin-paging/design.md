## Context

`readers/linkedin.py` loops `for page in range(done_pages, max_pages)` with
`max_pages = max_results_per_query // 10` (3 today), stops early on an empty
page or a page of fewer than 10 cards, and records `progress[title]["pages"]`
after each page. `common.finish` marks the title `done` when the call ends
without a stop. The run's state (`job_ids`, `last_request_at`, throttles,
retries) already spans calls, so pacing and "one posting page per job id per
run" hold across calls.

With 5 s pacing, a title costs 5 s per search page plus 5 s per new posting
inside the window. A broad title with 150 cards in the window costs at least
15 search pages and up to 150 posting pages: about 14 minutes, against about
3 minutes today.

Study results: _pending (see the proposal's study plan)._

## Goals / Non-Goals

**Goals:** every posting inside the window is read for each title; a call
stays about as long as today; nothing is opened twice in a run; the
throttling policy is unchanged.

**Non-Goals:** date sorting (LinkedIn ignores `sortBy` for visitors);
other providers; changing pacing or the throttle policy; parallel calls.

## Decisions (draft, confirmed after the study)

### D1. End of results, then a safety cap
Page until a page has fewer than 10 cards or none. `max_results_per_query`
becomes the safety cap (value from the study; expected 1000, the depth the
guest search is commonly reported to serve). Reaching the cap ends the title
and the summary says `cap_reached: true` so the report can mention it.

### D2. A time budget per call, at page boundaries
`CALL_BUDGET_SECONDS = 180`. Before requesting the next search page, the
reader checks the time spent in this call; past the budget it ends the call
with `more: true` and the title stays not done. A page already started is
always finished (its posting pages opened), so a call can run past the
budget by one page (at most 11 requests plus retry waits). The agent calls
again for the same title until `more: false`.

### D3. Resume re-reads the last page
On a call that continues a title (after `more: true` or a cool-down), the
reader starts one page back from the pages recorded (when at least one was
read). Cards already handled are skipped (counted in `duplicate_in_run`), so
the cost is one search request and a posting that moved back across the
boundary between calls is still found. Alternative: no re-read (cheaper,
can miss a posting when the relevance order shifts). To confirm with the
owner.

### D4. Throttle risk
No new limits: the existing per-run retry budget (6), cool-downs (15/30
minutes), and stop after the third throttle apply to the larger number of
requests. The provider file states that deep paging makes a throttle more
likely, and that titles not finished when LinkedIn stops are listed in the
report.

## Risks / Trade-offs

- More requests per run → more 429s; a third throttle ends LinkedIn for the
  run with some titles unread. Mitigated by importing after every call (no
  read posting is lost) and by not opening already-stored postings in later
  runs.
- Long runs: a search across many titles can take much longer than today.
  The report states it; the user can narrow titles or the window.
