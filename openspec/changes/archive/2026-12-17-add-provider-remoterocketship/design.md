## Context

The study is in the proposal. Remote Rocketship is a good index and a bad
source: its links are exact, its text is rewritten. The project already reads
postings on arbitrary company sites (`readers/agentic_search.py`): per-host
pacing, `robots.txt`, structured data, Ashby and Lever APIs, copies, closed
postings.

## Goals / Non-Goals

**Goals:** the newest remote postings per title and country, imported from
their original page.

**Non-Goals:** accounts, membership, or API keys; Remote Rocketship's
descriptions, salary estimates, or ghost scores; hybrid and onsite jobs;
getting past the 20 results by splitting searches.

## Decisions

### D1. One list page per title, two at most
`/remote-jobs/` with `jobTitle` and `locations` (the country and
`Worldwide`). When all 20 postings are inside the window, the worldwide list
alone is loaded too. No job pages, no `keywords=`, no `/api`.

### D2. The applied filters are checked
The site silently drops a filter it does not know and returns everything.
The page's data says which filters it applied: a missing one ends the title
as a problem, never as results.

### D3. Postings are read at the original
Links go through the `agentic_search` reading code under this provider's name.
`external_id` is the original link the list gives, `url` the original's own
link, `source_site` its host. Titles are not matched again: the site did it.
Greenhouse postings go through its public API, whatever the state of the
Greenhouse provider; links on other providers' sites are only reported. Alternative: hand the links to the agent for a separate
`agentic-search` call. Rejected: it would need that provider on, and results
would not show where they were found.

### D4. Countries as a hint
The listing's place goes into a `site_…` hint, never into the posting's
location, because it is Remote Rocketship's reading and not the company's.

### D5. Incomplete results are said
When the 20th posting is still inside the window, the summary says there may
be more, and the run report repeats it.

## Risks / Trade-offs

- [Terms forbid automated sessions; the IP may be blocked] → Stated before the
  user turns it on; at most two loads per title; a throttle follows the
  shared policy, and a block stops the provider for the run.
- [The page's data changes shape] → An unreadable page ends as "site may have
  changed", never as "no results".
- [Visitors may lose the links: today they are inside the page although the
  MCP server keeps them for members] → The reader reports postings without a
  link; if it becomes the rule, the official route is the fallback to study.
- [The study is one day, one country, three titles] → A real run in a second
  country is part of the tasks.
