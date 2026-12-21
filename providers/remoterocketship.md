---
id: remoterocketship
name: Remote Rocketship
kind: jobs
regions: [global]
access: scrapling
requires_login: false
live_walk: false
dependencies: [scrapling]
domains: [remoterocketship.com]
max_results_per_query: 40
min_seconds_between_requests: 5
last_verified: 2026-12-21
---

# Remote Rocketship

## Access method

Remote Rocketship collects jobs from companies' careers pages, most of them
remote, some hybrid or onsite. Its
membership is paid, but its list is open to visitors and carries the link
where each posting was found. It is used only to **find** postings; each one
is read at its original page. One command does both:

```
jt providers read remoterocketship <run_id> --title "<title>" --location "<country>"
```

- **The list** is loaded logged out in a headless Scrapling session: no
  cookies, no account, no window. Plain HTTP gets a `403` from Cloudflare.
  Address: `/remote-jobs/` with the title, the countries, the work modes the
  profile accepts, and the newest first.
- **The originals** are read as the agentic web search reads them: over plain
  HTTP with an honest identity, obeying each site's `robots.txt`, at least 5
  seconds between two requests to the same site, through the public posting
  data of Ashby, Lever, and Workable. Greenhouse postings are read through
  Greenhouse's public API **even when the Greenhouse provider is off**: the
  posting was found here.

Never, without exception:

- import Remote Rocketship's own text: it rewrites titles and descriptions
  and leaves sections out;
- open its job pages, its `/api`, or searches with `keywords=` (its
  `robots.txt` disallows the last two);
- sign in, use a member's key, or use its official MCP server from here (it
  gives visitors 10 results and no original link);
- open its pages any other way than through the reader.

## Search recipe

For each title in the run's `titles`, one call, then import, then the next
title. **One title at a time, never in parallel** (`reader_busy`).

1. Run the reader. `--location` is the profile's `country` as its English name
   (`PE` → `Peru`, `US` → `United States`); several are separated by `;`. The
   reader adds `Worldwide` when the profile accepts remote jobs, and asks for
   hybrid and onsite jobs when the profile accepts them. A country's results already include
   postings open to its whole region or to the world. Never pass a region such
   as "Latin America": it brings postings for any country in it. Use the
   title's English name when the profile has one: most postings are in English.
2. Read the summary (`read`):
   - `new`, `already_seen`, `outside_window`, `duplicate_in_run`, `copies`;
   - `may_have_more`: all 20 postings a visitor gets were inside the window.
     The reader then also loaded the worldwide ones. Say in the report that
     this title may have more postings;
   - `refused`, `gone`, `closed`, `unreadable`, `needs_browser`,
     `without_link`: not imported. Give the user the links in `refused` and
     `needs_browser`, so they can open them;
   - `no_structured_data`: see step 3;
   - `title_problem`: `place_not_applied` or `title_not_applied` means the
     site did not understand the country or the title. Correct it and call
     again only if you can; otherwise go on with the next title.
3. For each item in `no_structured_data`, open its numbered `text_file`, find
   the posting's first and last line, and pass them back; nothing is
   requested again:
   `[{"url": …, "lines": [first, last], "title": …, "company": …,
   "location": …}]` in a file given with `--found`, with title and company
   exactly as the page shows them. Never type or paste a description.
4. Import the drafts with your reading: `jt postings import <run_id>
   <drafts_path> --readings <file>`.

When every title is done, record `jt run provider <run_id> remoterocketship
--status ok`.

## Fields to extract

The reader fills each draft from the **original** page:

| Field | What it holds |
|---|---|
| provider | `remoterocketship` |
| external_id | the original link the list gave |
| url, source_site | the original posting's link and its host |
| title, company, location | as the original states them |
| country | the profile's country, only when the original's location names it |
| posted_at | the original's date; empty when it has none |
| description | the original's complete text, verbatim |
| contract_type, form_questions | when the original's data has them |
| `site_hires_in` | hint: the countries Remote Rocketship says the job hires in |
| `site_work_mode`, `site_city` | hints: the work mode and city Remote Rocketship gives |
| other `site_…` | hints from the original's data, never imported as they are |

Your reading (`--readings`, one per draft): `work_mode`, `work_mode_detail`,
`language`, `flags`, `published_salary`, as for every site. Decide the work
mode from the original: when it does not say it, leave it `null` and flag it,
naming what `site_work_mode` says.

When the original names other countries, or none, and only `site_hires_in`
includes the user's, add a flag (in the panel language): "Remote Rocketship
says it hires in <country>; the posting does not confirm it".

## Application form questions

Greenhouse postings bring theirs. For the others, not visible without
starting an application.

## Limits and etiquette

- **Terms of use** (remoterocketship.com/terms, updated 2026-09-22, read on
  2026-12-17): section 5 prohibits scraping and "running automated browser
  sessions", and says it may block IP addresses without notice. The reader is
  an automated browser session. No account is involved: the realistic
  consequence is that the site blocks the user's IP address for a while. Tell
  the user this before they turn it on.
- One list page per title, two when the first is full; at least 5 seconds
  between them.
- When the site asks to slow down (`429`, or a security check not passed), the
  reader waits and repeats, at most 3 times; then it cools down
  (`stopped.reason: throttled`, see the job-search skill). A `403` ends it for
  the run.
- Read-only: never apply, save, hide, or set alerts.

## Known pitfalls

- **20 per title.** Page 2 answers with page 1 for visitors. The newest come
  first, so a short window loses little: in Peru, 7 days had 26 postings for
  "Software Engineer", 4 for "Product Owner", and 1 for "QA Engineer".
- **Remote only by default.** Without the hybrid and onsite filters the list
  leaves those jobs out: a hybrid job in Lima was missed until 2026-12-21.
- **Dropped filters.** A country the site does not know is ignored and it
  answers with every job it has. The reader checks the filters it applied.
- **Wide titles.** "Software Engineer" also brings frontend or AEM roles, and
  "Product Owner" brings product managers. Filter and score as usual.
- **First seen is not published.** The window uses the date Remote Rocketship
  found the posting; the original's date is the one stored, and the import
  drops it when it is older than the window.
- **Same job in other providers.** A posting with the same original link is
  recognized. One found on LinkedIn has another link: it shows as a possible
  duplicate.
