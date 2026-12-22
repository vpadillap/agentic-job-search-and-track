---
id: talent-networks
name: Talent networks
kind: jobs
regions: [global]
access: http
requires_login: false
live_walk: false
dependencies: []
domains: [fullstack.com, jobsity.com, howdylatam.com, talently.tech, beon.tech, coderio.com, bluecoding.com, silver.dev, ioet.com, vairix.com, wizeline.com, wizeline.ai, azumo.com]
max_results_per_query: 100
min_seconds_between_requests: 5
last_verified: 2026-12-22
---

# Talent networks

## Access method

Talent networks are companies that find IT people, mostly in Latin America,
and place them with client companies in other countries (most of them in the
United States). Their open jobs are on their own careers pages, not always on
the big job sites. One provider reads them all, company by company, each
through its **public** data, over plain HTTP, with no account and no sign-in,
by the reader command:

```
jt providers read talent-networks <run_id> --title "<title>"
```

| Company | What it is | Read from (public, no key) |
|---|---|---|
| FullStack | US company, engineers in Latin America | its jobs page's data (`api-v1.fullstack.com/api/job-postings/public`, filtered by the profile's country; one posting per city, grouped into one job) and each job's own data |
| Jobsity | US company, engineers in Latin America | its careers site's data (`newcareers-api.jobsity.com/graphql`, open openings) |
| Howdy | US company, talent in Latin America | its careers page (`howdylatam.com/careers`) and each posting's structured data (`JobPosting`) |
| Talently | Peruvian talent network for companies abroad and in Latin America | its jobs pages (`talently.tech/trabajos?page=N`, the page's own data) |
| BEON.tech | US company, engineers in Latin America | its jobs page's data (`beon.tech/api/jobs`) |
| Coderio | engineers in Latin America for companies abroad | Lever's public postings (`api.lever.co/v0/postings/coderio`) |
| Blue Coding | remote developers in Latin America for US companies | Lever (`bluecoding`) |
| Silver.dev | Argentine recruiter for US startups | Ashby's public job board (`api.ashbyhq.com/posting-api/job-board/silver`) |
| DevSavant | engineers in Latin America for US companies | Ashby (`devsavant`) |
| ioet | engineers in Latin America for US companies | Teamtailor's public feed (`ioet.na.teamtailor.com/jobs.rss`) |
| VAIRIX | Uruguayan team for US companies | Teamtailor (`careers.vairix.com/jobs.rss`) |
| Wizeline | engineers in Latin America for global clients | Greenhouse's public Job Board API (`wizeline`) |
| Azumo | nearshore developers for US companies | Workable's public widget data (`apply.workable.com/api/v1/widget/accounts/azumo`) |

Each company's list is read **once per run** and kept in the capture folder
(`talent-networks-list-<company>.json`); every later title of the run is
matched against the kept lists without new requests. Only postings that match
the title and need their own page (FullStack, Howdy) cost a request each.

Forbidden, without exception:

- signing in, creating an account, or using a candidate area (Talently, Revelo,
  Turing and others have one: never);
- pressing Apply, filling a form, or sending anything to a company;
- reading these companies any other way than through the reader.

## Countries

A posting is kept when where it is open names the country or one of its
cities (place words), names the region or the whole world (region words,
"worldwide", "anywhere"), or says nothing beyond "remote": these companies
hire across Latin America, and many postings do not say where. It is dropped
(`other_country`) when it names only other places ("Buenos Aires", "Remote -
USA", "Argentina, Chile, Colombia, Mexico"). Jobsity names countries by code:
a posting with codes is kept only when the profile's country is one of them.
The first place word is the country's English name, which FullStack's filter
uses. A lookup for this global provider, not a coverage claim:

| Country | Place words | Region words | Last verified |
|---|---|---|---|
| PE | Peru; Perú; Lima; Arequipa; Trujillo; Cusco; Piura | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| MX | Mexico; México; CDMX; Mexico City; Ciudad de México; Guadalajara; Monterrey | LATAM; LatAm; Latin America; Latinoamérica; North America; Americas | 2026-12-22 |
| CO | Colombia; Bogotá; Bogota; Medellín; Medellin; Cali; Barranquilla | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| AR | Argentina; Buenos Aires; Córdoba; Cordoba; Rosario; Mendoza | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| CL | Chile; Santiago; Valparaíso; Valparaiso; Concepción | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| UY | Uruguay; Montevideo | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| EC | Ecuador; Quito; Guayaquil; Cuenca | LATAM; LatAm; Latin America; Latinoamérica; South America; Americas | 2026-12-22 |
| BR | Brazil; Brasil; São Paulo; Sao Paulo; Rio de Janeiro; Belo Horizonte | LATAM; LatAm; Latin America; South America; Americas | 2026-12-22 |

For a country not in this table the reader answers `missing_country`. Ask the
user once which words mark a job as being in their country (its English name
first, then its Spanish name and main cities) and pass them with
`--place-words "Bolivia; La Paz; Santa Cruz"`; they are saved in the user's
private settings (`provider-settings/talent-networks.json`).

## Search recipe

For each title in the run's `titles`, one call, then import, then the next
title. **One title at a time, never in parallel** (`reader_busy`).

1. Run the reader. `--location` is not used. Use the title's English name when
   the profile has one: almost every posting is in English (Talently's are
   often in Spanish: its Spanish titles are worth a call too).
2. Read the summary (`read`): `companies` (each company read, with `jobs`,
   `matched`, `new`; `from: kept list` when the run had it already),
   `companies_failed` (a company that did not answer or kept asking to slow
   down: it is tried again on the next call), `other_title`, `other_country`,
   `outside_window`, `new`, `already_seen`, `duplicate_in_run`, `capped`,
   `unreadable` (a posting whose own page could not be read; give the user its
   link), and `stopped`.
3. Import the drafts with your reading: `jt postings import <run_id>
   <drafts_path> --readings <file>`.

When every title is done, record `jt run provider <run_id> talent-networks
--status ok`, and name in the report the companies in `companies_failed`.

## Fields to extract

| Field | What it holds |
|---|---|
| provider | `talent-networks` |
| external_id | `<company>:<the company's own id>` (for example `jobsity:senior-data-engineer`) |
| url | the posting's page at the company or its job board |
| title, location | as the company states them |
| company | the company; for Talently, the client company it hires for (`site_via: Talently`) |
| posted_at | the company's date (FullStack: the first day the job was listed in the country) |
| description | the complete text, verbatim, from the company's own data |
| `site_network` | hint: which talent network published it |
| `site_work_mode`, `site_remote`, `site_job_type`, `site_seniority` | hints: what the company's data says |
| `site_salary` | hint: the range the company's data gives (Talently: USD, as its list shows; Ashby: its summary) |
| `site_client_city`, `site_timezone`, `site_english` | BEON.tech hints: where the client is, its time zone, the English level asked |
| `site_form_questions` | FullStack: the names of its application questions |

Your reading (`--readings`, one per draft): `work_mode`, `work_mode_detail`,
`language`, `flags`, `published_salary`, as for every site. Most of these jobs
are remote contracts with a company abroad: read the text for the contract
type (contractor or employee), the hours or time zone asked, and the English
level, and flag what the profile does not accept. A salary goes in
`published_salary` only when the posting's own text or data states it, with
its currency and period.

## Application form questions

FullStack's job data names its questions (`site_form_questions`). For the
others, not visible without starting an application.

## Limits and etiquette

- Every source is public data the companies' own pages use to show their jobs;
  no key, no account. `robots.txt` allows them (Howdy's disallows `/api/`,
  which is not used).
- At least 5 seconds between two requests to the same site (each company, or
  the job board it uses, is its own site). The first title of a run makes
  about 25 requests (one or a few per company); later titles reuse the kept
  lists.
- When a company asks to slow down (`429`), the reader waits and repeats, at
  most 3 times; if it keeps asking, only that company is skipped in that call
  and it is tried again on the next one. When no company answers at all (the
  network), the reader pauses (`stopped.reason: throttled`); the provider is
  never closed for a run.
- Read-only: never apply, save, or set alerts.

## Known pitfalls

- **FullStack repeats each job per city** (about 50 postings per job, 2,994 in
  all on 2026-12-22); the reader groups them by job.
- **FullStack's own search matches whole titles.** Its `search` takes
  `jobTitle=*words*` and gives nothing for "QA Engineer" when the job says
  "QA Automation Engineer", so the reader lists every job in the country and
  matches titles itself.
- **Old postings stay open.** BEON.tech keeps postings open for years; the
  window drops them.
- **Many say only "remote".** Such postings are kept; read the text for where
  the company really hires and flag it.
- **Studied and not added (2026-12-22):** Turing (its search answers nothing
  and most jobs are AI-training tasks), X-Team (its postings have no page of
  their own), Revelo, Andela, Toptal, Strider (jobs behind a candidate account,
  or two jobs with no data), Tecla (its server's certificate chain is
  incomplete for Python), South (refuses automated requests), Athyna and
  LatHire (job boards that collect other sites' postings, a different model).
