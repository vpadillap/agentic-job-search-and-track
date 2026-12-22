## Why

Many IT jobs for people in Latin America are published by **talent networks**:
companies that find engineers and other IT people in the region and place them
with client companies in other countries, mostly the United States (FullStack,
Jobsity, Howdy, Talently, and others). Their jobs are on their own careers
pages and often not on LinkedIn or Indeed. The owner asked to add, in one
change, the four companies they named and as many others with the same model
as can be read reliably.

## Study results (2026-12-22; logged out, real requests)

### The four companies named

| Company | Page | What answers, without an account |
|---|---|---|
| FullStack | `talent.fullstack.com/jobs` (an app; `noindex`) | The app's own public data, `api-v1.fullstack.com/api/job-postings/public`: 30 per page, `filter=region=<Country>` (276 postings in Peru), `search=jobTitle=*words*`. Each job is listed once **per city** (2,994 postings, about 50 per job); `/job-postings/<id>` gives the text by sections and the names of the form questions. Rapid requests got `ThrottlerException` (429) |
| Jobsity | `careers.jobsity.com/opportunities` | The page embeds every opening; its source, `newcareers-api.jobsity.com/graphql` (public, introspection off), gives the 22 open ones with `publishedAt`, text, requirement lists, and country codes |
| Howdy | `howdylatam.com/careers` | The page lists 17 postings; each posting's page has `JobPosting` data with `datePosted` and the countries it accepts (`applicantLocationRequirements`). `robots.txt` disallows `/api/` only |
| Talently | `talently.tech/trabajos` | The page's own data (`__NUXT_DATA__`): 10 per page, `?page=N` (43 in 5 pages), with publish date, country, city, modality, salary range in USD, the client company, and the text. `?search=` is ignored. A posting opens at `/trabajos?offer=<public_url>` |

### Others with the same model

Probed the careers pages of about 40 companies, the public APIs of Lever,
Greenhouse, Ashby, and Workable for about 90 board names, and opened the
single-page apps in a headless browser to see where their jobs come from.

| Company | Source | Open jobs | Added |
|---|---|---|---|
| BEON.tech | its page's data, `beon.tech/api/jobs` | 38 (some from 2022) | yes |
| Coderio | Lever `coderio` | 38 | yes |
| Blue Coding | Lever `bluecoding` | 3 | yes |
| Silver.dev | Ashby `silver` | 39 | yes |
| DevSavant | Ashby `devsavant` | 12 | yes |
| ioet | Teamtailor feed `ioet.na.teamtailor.com/jobs.rss` | 7 | yes |
| VAIRIX | Teamtailor feed `careers.vairix.com/jobs.rss` | 1 | yes |
| Wizeline | Greenhouse `wizeline` | 31 | yes |
| Azumo | Workable widget `apply.workable.com/api/v1/widget/accounts/azumo` (the search API answered 429) | 56 | yes |
| Turing | `work.turing.com/api/jobs/all` (POST) | 10 per page, mostly AI-training tasks | no: a search for "QA" answered 0 and posting pages redirect |
| X-Team | Bullhorn handler, 24 jobs | 24 | no: postings have no page of their own |
| Revelo, Andela | candidate area behind sign-in; Andela's Ashby board is empty | — | no |
| Toptal, Terminal, FullStack's Ashby | their own staff jobs, not placements | — | no |
| Strider | two postings on a Webflow page, no data | 2 | no |
| Tecla | public API, but its certificate chain is incomplete for Python's TLS | 33 | no |
| South, Distillery | `403` to plain requests | — | no |
| Athyna, LatHire | job boards that collect other sites' postings | — | no: another model |

### Where a job is open

Postings say it in many ways: a city, a country list, "LATAM", "Remote", or
nothing. FullStack is filtered by country at the source; Jobsity gives country
codes; Howdy gives the accepted countries; the rest give free text.

## Decisions (the owner asked for one change and as many companies as possible)

1. **One provider, `talent-networks`, with one reader** that knows each
   company and its source. A company is a line in the reader's list.
2. **Each company's list is read once per run** and kept in the capture
   folder; later titles match against it without requests.
3. **Titles are matched by the reader** for every company (as Get on Board's
   rule): FullStack's own search matches only whole phrases.
4. **A company problem never stops the others or closes the provider**: it is
   reported and tried again on the next call. Only when no company answers at
   all does the reader pause (a cool-down), in line with the rule that
   throttles never close a provider.
5. **Five seconds between two requests to the same site**, not across sites.

## Proving runs (temporary workspace, profile in Peru)

| Title | Window | Requests | Companies answered | New drafts | Seconds |
|---|---|---|---|---|---|
| Data Engineer | 14 days | 28 | 12 of 13 (Azumo 429, then fixed with the widget data) | 2 (Jobsity, BEON.tech) | 176 (one pause for every request) |
| Product Owner | same run | 1 | lists kept | 0 | 1 |
| QA Engineer | 30 days | 26 | 12 of 13 | 0 | 112 |
| Software Engineer | same run | 1 | 13 of 13 | 3 (Jobsity, BEON.tech, Coderio open to Peru) | 1 |

Every draft was accepted by the import.

## What Changes

- `providers/talent-networks.md`: global, `access: http`, no sign-in, the 13
  companies and their sources, country words, off by default.
- A reader, `src/jobtracker/core/readers/talent_networks.py`, registered with
  the `--place-words` option.
- Tests with fictional answers for each kind of source.
- `providers/agentic-search.md` (sites never read there), README job-site
  tables (en/es), `AGENTS.md`, `CHANGELOG.md`.

## Capabilities

### New Capabilities

- `provider-talent-networks`: reading the open jobs of talent networks through
  their public data.

## Impact

- New reader and provider file; no database change.
- Its domains go into `domains`, so the agentic search stops reading those sites.
