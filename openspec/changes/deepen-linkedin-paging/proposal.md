## Why

The LinkedIn reader reads at most 3 guest search pages (30 cards) per title
(`max_results_per_query: 30`, decided in `add-provider-linkedin` L4 and
`add-linkedin-reader` D1 to keep one call near 3 minutes and to go easy on
LinkedIn). LinkedIn returns visitors' results in relevance order, not by
date, so inside a 7-day window the postings beyond the 30th are never seen.
The provider file already warns that "the newest postings can sit beyond
page 3".

In a real search for QA / Product Owner / Business Analyst titles in Peru
(2026-11-28) the user could not tell whether a posting they were looking for
was on LinkedIn at all, because only the first 30 results per title were
read. The owner's direction: every posting inside the run's age window is
read for each title.

## What Changes

- **Page to the end of the window.** For each title the reader keeps paging
  the guest search until a page has fewer than 10 cards or none, instead of
  stopping after 3 pages. A safety cap stays (`max_results_per_query`
  raised to the depth LinkedIn actually serves; the study decides the value,
  expected near 1000), so a looping or odd answer can never page forever.
- **Calls stay short.** A deep title can mean dozens of search pages and
  hundreds of posting pages: far more than one tool call. One call reads
  until a time budget (about 3 minutes, the length it has today) is spent at
  a page boundary, then ends with `more: true`; the agent imports the drafts
  and calls again for the **same** title, which goes on from the next page.
  The title is done when a call ends with `more: false`.
- **Unchanged rules:** at least 5 s between requests (also across calls),
  one posting page per job id per run, never a posting stored by an earlier
  run or outside the window, one call at a time, and the whole throttling
  policy (retries, 15/30-minute cool-downs, stop after the third throttle in
  a run).
- **Resume across calls and cool-downs.** The run's reader state already
  records the pages read per title and the job ids handled; a later call
  (after `more: true` or after a cool-down) goes on from there. Because the
  order is relevance, not date, it can shift between calls; the design
  decides whether to re-read the last page on resume (one extra request) so
  a posting moved across the page boundary is not lost.
- **Throttling risk is stated.** More requests per title make a throttle more
  likely. The provider file says so, and the job-search report says how many
  LinkedIn requests a run used and which titles were not finished when
  LinkedIn stopped.
- Provider file (`providers/linkedin.md`), reader
  (`src/jobtracker/core/readers/linkedin.py`), its tests (fictional
  fixtures), the job-search skill's LinkedIn step if needed, and a CHANGELOG
  entry.

## Study (before the design is final; needs the owner's approval)

Logged out, plain HTTP, the reader's exact headers, no cookies, no redirects
followed, at least 5 s between requests (10 s used for the study), **search
pages only** (no posting pages), only while no LinkedIn reader call of a real
run is running on this connection:

1. For 2 titles in Peru with `f_TPR=r604800` (one broad, such as "QA
   Analyst", one narrow, such as "Product Owner"), page `start=0,10,20,…`
   until a page has fewer than 10 cards or none, or 40 pages, whichever comes
   first. Record the cards per page, the dates on the cards, repeated job
   ids across pages, and the page where it ends.
2. Note whether deep pages still carry cards inside the window (are later
   pages all older than 7 days, or mixed?), and whether LinkedIn ends with a
   short page, an empty page, or another answer (status, redirect).
3. Optionally, one request each for `f_TPR=r259200` (3 days) on the narrow
   title: if LinkedIn honours any number of seconds, short windows need
   fewer pages. Only recorded; using it would change the "Only the filters
   LinkedIn offers visitors" requirement and is decided with the owner.
4. Stop the study at the first 429/999/redirect: no retries.

About 40–90 requests at most. Findings go into `design.md` before
implementation.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `provider-linkedin`: "Pacing and stop conditions" (no 3-page limit: page
  to the end of the window, under a safety cap, in calls bounded by a time
  budget that resume) and "Drafts for the agent's reading" (the summary says
  whether the title has more to read).

## Impact

- Code: `src/jobtracker/core/readers/linkedin.py` (paging loop, time budget,
  `more` in the summary, resume). `readers/common.py` only if the time budget
  or `more` belongs there; no other reader changes.
- Provider file: `providers/linkedin.md` (front matter cap, recipe step 1–2,
  "What the reader does", "Limits and etiquette", "Known pitfalls").
- Skill: `.claude/skills/job-search/SKILL.md` only if its LinkedIn wording
  assumes one call per title.
- Tests: `tests/test_linkedin_reader.py` with the fake fetcher and clock.
- No database or CLI change expected.
