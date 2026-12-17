## Why

LinkedIn returns results by relevance, so postings inside the window can sit
past the first pages. On 2026-11-28 the owner raised the limit from 3 pages
(30 results) to 10 (100 results) per title, which the reader already obeys.
Two problems remain:

- A title with many new postings can take 10 minutes or more in one call. If
  the call is cut off, the postings it had read are lost for that run: they
  are marked as read, but their drafts were never written.
- The specification still says 3 pages.

## Owner's decisions (2026-12-17)

This change was first written to read up to about 1,000 results per title,
after a study of 40 to 90 requests. The owner found that too extreme. Kept:
the limit of 100 and reading in parts. Dropped: the 1,000 results, the study
(it only served to choose that limit), and reading the last page again when a
title goes on (one more request per part, for little).

## What Changes

- **Reading in parts.** After 3 minutes a call starts no new search page. It
  finishes the current one, writes its drafts, and answers `more: true`; the
  agent imports them and calls again for the same title.
- **Calls cut off lose nothing.** The next call forgets what the lost one
  read and reads it again.
- **The lock** is renewed at every request, so a cut-off call blocks the next
  one for 5 minutes instead of 30.
- **`cap_reached`** says when the 100 results were all read and there may be
  more.

Pacing, one posting page per job id per run, and the throttling policy do not
change. The number of requests per title does not change either.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-linkedin`: page limit, reading in parts, calls cut off.

## Impact

- `readers/linkedin.py`, `readers/common.py` (an unfinished title is not
  marked done; a reader may give a shorter lock time), `providers/linkedin.md`,
  the job-search skill, tests, `CHANGELOG.md`.
