---
id: talently
name: Talently
kind: jobs
regions: [global]
access: http
requires_login: false
live_walk: false
dependencies: []
domains: [talently.tech]
max_results_per_query: 100
min_seconds_between_requests: 5
last_verified: 2026-12-22
---

# Talently

## Access method

Talently is a talent network: a Peruvian talent network that places people with companies abroad and in Latin America. Its open jobs are on its own careers
page, not always on the big job sites. It is read through its **public**
data, over plain HTTP, with no account and no sign-in, by the reader command:

```
jt providers read talently <run_id> --title "<title>"
```

Read from: its jobs pages (`talently.tech/trabajos?page=N`), reading the page's own data (`__NUXT_DATA__`).

Its list is read **once per run** and kept in the capture folder
(`talently-list.json`); every later title of the run is matched against the kept
list without new requests.

Forbidden, without exception:

- signing in, creating an account, or using a candidate area;
- pressing Apply, filling a form, or sending anything to the company;
- reading it any other way than through the reader.

## Countries

A posting is kept when where it is open names the country or one of its
cities (place words), names the region or the whole world (region words,
"worldwide", "anywhere"), or says nothing beyond "remote": talent networks
hire across Latin America, and many postings do not say where. It is dropped
(`other_country`) when it names only other places ("Buenos Aires", "Remote -
USA", "Argentina, Chile, Colombia, Mexico"). A lookup for this
global provider, not a coverage claim:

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
private settings (`provider-settings/talently.json`).

## Search recipe

For each title in the run's `titles`, one call, then import, then the next
title. **One title at a time, never in parallel** (`reader_busy`).

1. Run the reader. `--location` is not used. Titles: **English and Spanish**: its postings use both ("Backend Engineer" and "Ingeniero Full Stack .NET"), so search each title under both names, one call each (the English name first).
2. Read the summary (`read`): `jobs` (open jobs in the list), `from` (`site`,
   or `kept list` when the run had it already), `other_title`,
   `other_country`, `outside_window`, `new`, `already_seen`,
   `duplicate_in_run`, `capped`, `unreadable` (a posting whose own page could
   not be read; give the user its link), and `stopped`.
3. Import the drafts with your reading: `jt postings import <run_id>
   <drafts_path> --readings <file>`.

When every title is done, record `jt run provider <run_id> talently --status ok`.

## Fields to extract

| Field | What it holds |
|---|---|
| provider | `talently` |
| external_id | the offer's public address |
| url | `talently.tech/trabajos?offer=<public address>` |
| company | the client company it hires for (`site_via: Talently`) |
| `site_salary` | the range its list shows, in USD |
| title, location | as the company states them |
| company | Talently, unless a row above says otherwise |
| posted_at | the company's date |
| description | the complete text, verbatim, from the company's own data |
| `site_work_mode`, `site_remote`, `site_job_type`, `site_seniority`, `site_department` | hints: what the company's data says |

Rows above override the general ones. Your reading (`--readings`, one per
draft): `work_mode`, `work_mode_detail`, `language`, `flags`,
`published_salary`, as for every site. Most of these jobs are remote
contracts with a company abroad: read the text for the contract type
(contractor or employee), the hours or time zone asked, and the English
level, and flag what the profile does not accept. A salary goes in
`published_salary` only when the posting's own text or data states it, with
its currency and period.

## Application form questions

Not visible without a candidate account (never create one).

## Limits and etiquette

- Its source is public data the company's own pages use to show its jobs; no
  key, no account. `robots.txt` allows it.
- At least 5 seconds between two requests to the same site. Requests per run:
  one per page (about five); later titles reuse the kept list.
- When it asks to slow down (`429`), the reader waits and repeats, at most 3
  times; if it keeps asking, does not answer, or answers with a server error
  (5xx), the provider pauses (`stopped.reason: throttled`, a cool-down) and the
  same run goes on after it. It is never closed for that.
- An answer that is not what the reader expects (another error, or data
  without a job list) closes it for the run (`stopped.reason: error`,
  `site_may_have_changed: true`): tell the user, the site may have changed.
- Read-only: never apply, save, or set alerts.

## Known pitfalls

- **It has a candidate area.** Never sign in or create an account; the public pages are enough.
- **Many texts are in Spanish** even when the title is in English: the posting's language decides the documents' language, not the title's.
- **Many postings say only "remote".** They are kept; read the text for where the company really hires and flag it.
