## Why

The salary column shows one thing: a suggestion built from two comparable,
linked sources, or "no reliable data". In practice the agent researches each
posting on its own: the evidence cache reuses data only when company, role,
and location all match (60 days), so market data for a role (role, level,
country) found for one company is never reused for the next company, and the
same Glassdoor and web searches are repeated for every posting. And what a
job seeker needs is an informed suggestion, not only a count of sources. The
owner wants the agent to analyse everything available (including what similar
companies offered the user), search only what is missing, justify its
suggestion in a short note, reuse what it already found, and more salary
sources studied and added over time.

## What Changes

### The agent analyses, then suggests with a short note

The salary research becomes the agent's analysis, not a rule applied posting
by posting:

1. **It gets all the data available** for the posting, gathered by one
   command: the salary the posting offers (monthly); the user's own history,
   meaning salaries **offered to the user** (recorded on applications) and
   salaries published in stored postings, each with its company's profile
   (industry, size, type), level, country, work mode, and date; and the
   salary evidence already stored and still fresh for the posting's keys
   (below).
2. **It searches only what is missing**: the same company's salary references
   on the web first (for example Glassdoor's reports for that company and
   role), then the market (similar positions and industries, same country and
   level) from the salary sources; never a source already checked for the same
   key recently.
3. **It proposes a suggested range with a short note** that justifies it in
   one or two sentences, for example: "Close to what similar large banks
   offered you (2 offers, 2026) and to Glassdoor's reports for this company (7
   reports; one far above the rest set aside)". Data from the same company
   weighs more; otherwise the agent extrapolates from **similar companies**
   (industry, size, type, level), which is the usual case, and says so.

The salary column shows the **offered** salary when the posting has one, and
the **suggested** range with its note and how many sources of which kind
support it; the detail lists every input it used (each history item and web
source, with its link or reference), what was set aside and why.

**The evidence rule** (owner's decision, 2026-11-19; `AGENTS.md` rule 3
changes accordingly): every suggestion cites at least one source. When it
rests on references for the same company or on the user's own history, one
source can be enough, and the note says how many and what kind. When it rests
only on the market, at least two comparable sources are needed, as today.
Without any source: "no reliable data", with what was checked. Nothing comes
from the model's own knowledge.

### Currency

The project is for every country. A salary is in the currency that fits the
posting: the one it publishes; otherwise the one this employer pays in for
that country (usually the local currency, often USD for a foreign employer
hiring remotely). The agent chooses it for each suggestion and says why in the
note when it is not the local currency. The user can type any currency code
for the salary they asked for and were offered; the form starts from the most
likely one, never from a fixed currency.

### Company profiles

To compare companies, each company the user meets gets a short profile:
industry, size band (for example "1,001–5,000 employees"), and type (bank,
consultancy, outsourcing, startup, public sector…), taken from the posting's
own text or from a source with a link (for example the company's page on a
job site); otherwise "unknown". The agent fills it in when it reads a posting
or researches a salary, through the CLI; it is reused for every later posting
of that company.

### Research once, reuse everywhere

- **Market evidence** is kept by role family, level, country, and currency
  and reused for every posting that matches, whatever the company, for a
  limited period (30 days, configurable later).
- **Company evidence** is kept by company, role family, and country (60
  days).
- **"Nothing found"** is remembered the same way, so the agent does not search
  again for the same key in that period.
- The agent groups a run's postings by these keys and researches each key once
  per run, not once per posting.

### More salary sources

A study, logged out with real requests, of salary sources for Peru first and
the other countries the job sources cover: Indeed's salary pages,
Computrabajo, Bumeran, Payscale, Talent.com, SalaryExpert, Levels.fyi (tech),
official occupational data (for example Peru's labour ministry), and published
salary surveys. Each source chosen by the owner becomes a provider file
(`kind: salary` or `both`), with a salary reader when it is mechanical, and
says whether it gives company-level data (for a) or market data (for b).
Sources can keep being added later the same way, including through
`/add-provider`.

#### Study results (2026-11-19; Peru, "data engineer", logged out, plain HTTP)

| Source | Answer | What it gives | Scope | Notes |
|---|---|---|---|---|
| Indeed salaries (`pe.indeed.com/career/<title>/salaries`) | 200, data in the HTML and in structured data | average and typical range, sample ("50 salaries taken from Indeed postings"), country | market (role, country; no level) | The Spanish text says "S/ 61,698 por mes" while its structured data says per **year**: the reader must take the period from the structured data. Cheapest to read |
| Computrabajo (`pe.computrabajo.com/salarios/<title>`) | 200, page without the figure | median per month and the number of salaries it is based on, filled in by JavaScript | market | Needs the browser (Scrapling, as Bumeran) |
| Bumeran (`/salarios`) | 200, application shell | — | — | Needs the browser; not studied further |
| Glassdoor | 403 by plain HTTP | company and role reports (already a salary reader with Scrapling) | company and market | Only the market page was integrated; the company step was missing until 2026-12-21 (see "Correction") |
| SalaryExpert | 403 (bot wall) | estimates by job and country | market (modelled, not reported) | Modelled figures; weak evidence |
| Levels.fyi | 405 (bot wall) | tech compensation by company and level | company | Little coverage for Peru |
| Payscale | 404 for Peru | — | — | No Peru page at the usual address |
| Talent.com | 404 for this query | — | — | Address format to be found |
| Ponte en Carrera (MTPE, official) | 200, JavaScript redirect | salaries by occupation | market (occupation, not title or level) | Needs the browser to study |

Recommendation: add **Indeed salaries** first (plain HTTP, sample size, a
reader is simple; period from the structured data) and **Computrabajo** second
(Scrapling). Leave SalaryExpert, Levels.fyi, Payscale, and Talent.com out for
Peru; study the official data later with the browser. The owner chooses.

#### Global study (2026-11-19; "data engineer" and Spanish titles; through Scrapling)

The owner chose Indeed and Computrabajo and asked for more global coverage.
Plain HTTP is refused by Indeed after a few requests (403), so every salary
reader uses a Scrapling session, as the job readers do.

| Source | Countries read | What it gives | Notes |
|---|---|---|---|
| Indeed salaries | PE, MX, CO, CL, AR, ES, GB, BR (and US) | median, 10th and 90th percentile, currency, period, sample, update date | Period only from structured data. Data quality varies: AR updated in 2024 with 2 salaries; MX shows an implausible monthly median. The agent judges and may set aside |
| Computrabajo salaries | PE, MX, CO, CL, AR, EC | monthly median, sample, lowest and highest, the median at listed companies | Spanish, common titles only ("analista de datos" yes, "ingeniero de datos" no data in PE and MX). Company medians are company references |
| Payscale | US, MX (no Peru page) | 10th–90th percentiles, median, currency, period in structured data | Candidate for a later reader |
| Talent.com | US, ES | percentiles, median, currency, period in structured data | Candidate for a later reader; country address format to confirm |
| Levels.fyi | — | — | No pages at the addresses tried |

Implemented: the Indeed and Computrabajo salary readers (shared pacing and
cool-down), checked for real in PE and MX (Indeed) and PE and CO
(Computrabajo). The owner then chose Payscale and Talent.com too: both are read through one
parser of their structured distribution (Payscale: `OccupationAggregation`,
figures as text; Talent.com: `Occupation`), checked for real in GB and MX.
Every salary reader now returns `warnings` for weak figures (a very wide
range, a small sample, an old or missing update date).


## Capabilities

### New Capabilities

- One `provider-<source>` capability per salary source the owner chooses
  after the study.

### Modified Capabilities

- `salary-suggestions`: the agent's analysis of all available data with a
  justifying note; the evidence rule per kind of source; outliers recorded;
  evidence reused by role and country; company profiles.
- `search-results-board`: the salary column shows the offered salary and the
  suggestion with its note; the detail lists every input.

## Impact

- `core/salary.py` (keys and reuse, the user's history with company profiles,
  the evidence rule per kind, set-aside records, the note), a migration
  (company profiles; scope, role family, and level on evidence; set-aside
  reasons; the suggestion's note and kinds of sources), CLI (`jt salary
  lookup` returns everything available; `jt salary set` takes the note;
  `jt companies profile` records a company's profile), `AGENTS.md` rule 3, the salary guide and `job-search` skill, the Search board's
  salary cell and detail (en/es), new provider files and readers after the
  study; tests.

## Correction (2026-12-21)

This change promised the same company first, but its study took Glassdoor's
company reports as "already integrated" and only the page of a title in a
whole country existed. In the owner's data, no stored evidence came from a
company and none of the suggestions rested on one.

Study (logged out, 11 pages, 20 seconds apart, no refusal):

| Page | Result |
|---|---|
| Company search | Lists the companies with their id, reviews, and salaries; two may share a name |
| Company salaries in a country (`/Salary/<company>-<country>-Salaries-EI_IE<id>…`) | Titles with number of reports, latest date, and percentiles, 10 per page; the next pages open too |
| The same with `filter.jobTitleFTS=<word>` | Only titles with that word (333 titles became 10), but it misses some: a company with a "Semi Senior QA Automation" answered none for "QA". So the full list is read first and the filter only helps with long ones |
| One title (`…-EJI_IE<id>…`) | Its reports one by one: pay, years of experience, city, date |

The figures are shown blurred to visitors and come in the page's data; the
owner approved reading them there, without an account. Many reports are old:
in one title, 8 of the 10 shown were over 18 months.

What changed: the company reader (`readers/glassdoor_company.py`,
`--company`, `--employer`, `--job-url`), the company first in the salary
guide, low confidence for the market alone, and no suggestion from wide or
mixed-level market ranges.
