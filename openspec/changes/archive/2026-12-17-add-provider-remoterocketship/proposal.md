## Why

Remote Rocketship (`remoterocketship.com`) collects remote jobs from the
careers pages of companies and says, for each one, where it found it ("Where
this job comes from: posted on <company>'s careers page"). Membership is paid,
but searching is open to visitors. The owner proposed using it to **find** the
postings and then going to the original one.

That covers a gap: the agentic web search has to guess which companies are
hiring; here one page gives the direct links to the newest remote postings
for a title and a country.

## Study results (2026-12-17; logged out, real requests, 6 s or more apart)

### Ways in

| Route | Result |
|---|---|
| Plain HTTP, pages | `403`, Cloudflare check (home, terms, API docs, a job page). Only `robots.txt`, sitemaps, and the agent files answer `200` |
| Headless Scrapling session, no account | `200` on every page load, 10–13 s each, no check shown |
| Official MCP server (`/api/openclaw/mcp/`, published for agents) | Works without an account, over plain HTTP: the newest **10** matches per search, with `postedWithinDays` and a country filter. **No original link** ("members only"); page 2 answers `401` |
| Official REST API | Needs a paid member's key |

### What the listing page gives

`/country/<country>/jobs/<title>/`, newest first. The page's own data
(`__NEXT_DATA__`) holds 20 postings, each with title, company, date first
seen, place, and **`url`: the original posting**. The job's page is not
needed.

| Title, in Peru | Total | New this week | Read | With original link | Oldest of the 20 |
|---|---|---|---|---|---|
| Software Engineer | 398 | 26 | 20 | 20 | 7 days |
| Product Owner | 45 | 4 | 20 | 20 | 41 days |
| QA Engineer | 26 | 1 | 20 | 20 | 7 months |

- **20 per title is the limit for visitors**: `?page=2` goes back to page 1.
  In a 7-day window that covered two of the three titles completely; the
  broadest one had 26 new postings.
- The originals are on Ashby, Greenhouse, Recruitee, Breezy, Workable, Zoho
  Recruit, Teamtailor, BambooHR, Rippling and similar boards.
- The site has 2,678 title pages and about 200 country pages, listed in its
  sitemaps.
- Results "in Peru" include postings open to Latin America and worldwide.

### Its descriptions cannot be used

One posting was compared with its original. Remote Rocketship rewrites the
text: the title changed ("SIP/PSTN" became "SIP/WebRTC"), and the
introduction, the "Nice to have" section, and the company text were missing.
Importing it would break the project's verbatim rule. **Only the original's
text can be imported.**

### Can we read the originals?

The 20 Software Engineer links, through today's `agentic-search` reader in a
temporary workspace:

| Outcome | Links |
|---|---|
| Complete draft from the original (with date) | 10 |
| Read, title worded differently: needs the agent's yes | 2 |
| Read, no structured data: the agent points at the lines | 2 |
| Refused as a block, by mistake (Workable, see below) | 3 |
| On a site with its own provider (Greenhouse 1, Computrabajo 1) | 2 |
| Not allowed by the original site's `robots.txt` | 1 |

So 14 of 20 are readable today, and up to 18 with the Workable fix and the
Greenhouse reader.

**Workable:** its page answers normally, but it loads a captcha script and
our reader takes the word for a block. Its public posting data
(`/api/v2/accounts/<company>/jobs/<code>`) answered `200` with every country
the job hires in. This bug already affects the agentic search today.

### Rules of the site

- **`robots.txt`** allows the country and title pages. It disallows `/api`
  (except the agent files it names) and, since 2026-12-16, searches with
  `keywords=`. The route below uses neither.
- **Terms** (updated 2026-09-22), section 5: "Scraping the Platform, running
  automated browser sessions, or performing request bursts that mimic scraping
  is prohibited"; it may block IP addresses without notice. Section 4 bans
  bulk export and building a competing job board. **The recommended route is
  an automated browser session, so it goes against these terms**, as with
  Glassdoor. No account is involved: the realistic consequence is an IP block.

## Recommended route

1. **Find:** one listing page per title, logged out; a second, worldwide
   only, when the first is full.
2. **Keep** the postings inside the run's window.
3. **Read the original** at its own site, with the existing reading code.
4. **Import** the original's link, title, date, and text. Remote Rocketship
   contributes only the link and the countries it lists, as a hint: originals
   often say just "Remote".

A posting whose original cannot be read is reported with its link, never
imported from Remote Rocketship's text.

Because the stored link is the original's, a posting another provider already
brought with the same link is recognized as seen.

**Alternative without breaking the terms:** the official MCP server. It gives
10 per title instead of 20 and no original link, so the agent would have to
look for each original by web search. Slower and less certain.

## Owner's decisions (2026-12-17)

1. **Route:** the listing page, searching worldwide together with the country.
2. **Greenhouse originals** are always read, even with Greenhouse off: the
   posting was found by another source.
3. **Errors found on the way** are fixed inside this change.
4. **Order:** this change goes ahead of `deepen-linkedin-paging`.

### Found while building

- `/remote-jobs/?jobTitle=…&locations=Peru,Worldwide` takes any title and
  country by name, so no table of addresses is needed. It gives the same
  results as `Peru` alone, which already includes regional and worldwide
  postings. The worldwide list alone adds 16 others, so it is loaded when the
  first list is full.
- `locations` must be one comma-separated value: repeated, the site drops it
  and answers with its 15,813 jobs. The reader checks the applied filters.
- "Latin America" as a place means any country there (14 of 20 were only for
  Brazil), so it is not used.
- The first study pass was cut off by a missing browser and lost one posting
  it had drafted. Interrupted calls now read those postings again.

### Proving runs (7-day window, temporary workspace)

| Country | Title | Links in the window | Complete drafts | Need their lines pointed at | Not read |
|---|---|---|---|---|---|
| PE | Software Engineer | 22 | 16 | 3 | 1 `robots.txt`, 1 Computrabajo, 1 copy |
| PE | Product Owner | 3 | 3 | 0 | 0 |
| PE | QA Engineer | 1 | 0 | 1 | 0 |
| MX | Data Engineer | 6 | 4 | 2 | 0 |

Every draft was accepted by the import; 2 of the 23 were dropped because the
original's date was older than the window. The longest call took 96 seconds.

## What Changes

- `providers/remoterocketship.md`: global, remote jobs, `access: scrapling`,
  no sign-in, 20 results per title, terms risk stated. Off by default.
- A reader, `src/jobtracker/core/readers/remoterocketship.py`: reads the
  listing, filters by window, and reads the originals with the
  `agentic-search` reading code.
- `agentic_search.py`: Workable postings from their public data; a captcha
  script on a normal page is not a block; removed Ashby postings and pages
  the browser could not open are reported; a cut-off call loses nothing.
- LinkedIn: the test and texts that still said 3 pages follow the cap of 100
  the owner set in `08e7f93`.
- Tests with fictional pages, README job-site tables (en/es), `CHANGELOG.md`.

## Capabilities

### New Capabilities

- `provider-remoterocketship`: finding remote postings through Remote
  Rocketship and reading each one at its original site.

### Modified Capabilities

- `provider-agentic-search`: what counts as a refusal, and interrupted calls.

## Impact

- New reader and provider file; shared use of `agentic_search.py`.
- No database change expected.
- Its domain goes into `domains`, so the agentic search stops reading it.
