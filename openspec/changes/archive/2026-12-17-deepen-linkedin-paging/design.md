## Context

The run's state already keeps the pages read per title and the job ids opened,
for throttles. A title costs at least 5 seconds per search page and per new
posting: about 4 minutes for 4 full pages.

## Goals / Non-Goals

**Goals:** short calls; nothing lost when one is cut off.

**Non-Goals:** more than 100 results per title; changes to pacing or
throttling; other readers.

## Decisions

### D1. Time limit at page boundaries
`CALL_SECONDS = 180`, checked before each search page after the first of the
call. A page already started is finished, so a call lasts up to about one
page longer. Stopping inside a page would need to remember its cards.

### D2. Undo a call that was cut off
A call notes in the state where it started (`open_call`) and removes the note
when it finishes. A note found at the start means the previous call was cut
off: its pages and job ids are forgotten. Alternative: write the drafts after
each posting. Rejected: the drafts file would be read by the agent half done.

### D3. The last page is not read again when a title goes on
The order can shift between calls, so a posting may be missed. Calls follow
one another within minutes, and the next search finds it again.

## Risks / Trade-offs

- [A cut-off call repeats its requests] → At most one part (about 45), only
  after a cut.
- [A long wait could look like a dead call] → The longest wait between two
  requests is about 150 seconds; the lock is dropped after 300.
- [LinkedIn may throttle long before 100 results] → In the real try
  ("QA Engineer", Peru, 5 seconds between requests) it answered 429 seven
  times in 18 requests, and again on the second request after a 15-minute
  cool-down. The 10 postings read were kept and the title resumed at its
  second page. Whether a slower pace helps was not studied; it would be its
  own change.
