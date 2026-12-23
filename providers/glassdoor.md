---
id: glassdoor
name: Glassdoor
kind: both
regions: [global]
access: scrapling
requires_login: false
live_walk: false
dependencies: [scrapling]
domains: [glassdoor.com, glassdoor.*]
max_results_per_query: 150
min_seconds_between_requests: 5
last_verified: 2026-12-21
---

# Glassdoor

## Access method

A **headless Scrapling stealth session**, logged out: no cookies, no account,
no sign-in, a new session for every call, discarded after it. No browser
window opens. Every Glassdoor page is opened by the reader commands, never by
you:

```
jt providers read glassdoor <run_id> --title "<title>"
jt providers salary glassdoor --title "<title>" [--title "<variant>" …]
```

Glassdoor is protected by Cloudflare. A study on 2026-11-18 found that plain
HTTP and a plain headless Chromium get 403, and that an ordinary visible
browser gets Cloudflare's check on any second search (including the site's
own "Show more jobs"). Scrapling's stealth session gets through: searches,
"Show more jobs", posting pages, and salary pages. No account of the user is
involved, so getting past this automated check puts no account at risk.

Forbidden, without exception and without fallback:

- opening Glassdoor yourself (curl, a script, a fetch tool, a browser, the
  browser extension): only the reader commands open Glassdoor;
- the user's Glassdoor account, session, or browser, and signing in;
- calling Glassdoor's internal endpoints directly (`/graph`,
  `/job-search-next/bff/…`, `/autocomplete/…`): more results are loaded only
  by the page's own "Show more jobs" button;
- page 2 URLs (`…_IP2.htm`): logged out they repeat page 1.

If a reader reports that Glassdoor stopped (see "Stop conditions"), do not
try another way: tell the user what it said.

## Countries

Glassdoor searches a country by its own id. Verified ids (a global provider
uses this table as a lookup; it is not a coverage claim):

| Country | Glassdoor id | Place | Last verified |
|---|---|---|---|
| PE | 189 | peru | 2026-11-18 |

For a country not in this table the reader answers `missing_country`. Then
ask the user, once: "search any job title for your country on glassdoor.com
in your own browser and paste the address of the results page". Pass it with
`--search-url "<address>"`; the reader takes the country's id from it and
saves it in the user's private settings (`provider-settings/glassdoor.json`),
so later calls need nothing. An address that is not a Glassdoor job search
(`/Job/…-SRCH_IL.0,<n>_IN<id>…`) is refused.

## Search recipe

For each title in the run's `titles`, one call, then import, then the next
title. **One title at a time, never in parallel** (the reader refuses a
second call while one is running: `reader_busy`).

1. Run the reader: `jt providers read glassdoor <run_id> --title "<title>"`
   (add `--search-url` only as described in "Countries"). Glassdoor is
   searched for the whole profile country; `--location` is not used. A
   call takes about 5 seconds per new posting plus a minute for the search:
   a title with 100 new postings takes about 10 minutes. Postings stored by
   an earlier run are not opened again, so later runs are faster.
2. Read the summary (`read`): `site_total` (results Glassdoor reports),
   `listed` (cards loaded), `new`, `already_seen`, `outside_window`,
   `duplicate_in_run`, `unreadable` (postings skipped because their page had
   no readable description), `source` (where the results were read from),
   `no_results`, `title_problem`, `site_may_have_changed`, `title_retries`, and
   `stopped`. When `listed` is less than
   `site_total`, say so in the run report (the site stopped offering more, or
   the cap of 150 was reached).
   - `no_results: true`: Glassdoor found nothing for this title. Go on with
     the next title. Its page title may still say "1 job" (see "Known
     pitfalls").
   - `title_problem` (`{kind, detail}`): this title ended early, after the
     reader loaded the search page a second time (`no_results_read`) or
     after two postings in a row without a description (`no_description`).
     Import what it wrote, go on with the next title, and name it in the run
     report. Glassdoor is not stopped: every title is tried.
   - `site_may_have_changed: true`: every title so far ended with the same
     problem. Go on with the remaining titles, and tell the user Glassdoor's
     pages may have changed (the project needs a fix).
3. If `drafts_path` is set, read that file, decide each draft's reading (see
   "Fields to extract"), write all readings into one JSON list in the capture
   folder (for example `<capture_folder>/glassdoor-readings-1.json`), and
   import: `jt postings import <run_id> <drafts_path> --readings <readings file>`.
   Never copy or retype a description.
4. If `stopped` is set, import the drafts it wrote before stopping, then:

   - reason `throttled`: Glassdoor is cooling down until `resume_after`. Go on
     with the next provider and tell the user when Glassdoor may go on. After
     that time, if the user wants to wait, call it again in this run for
     the titles not done yet; a call before then is refused with
     `provider_cooling` and sends nothing. If the run is finished first,
     Glassdoor is recorded as failed with reason `throttled`.
   - any other reason: stop Glassdoor for this run. The reader already
     recorded it as failed and refuses further calls in this run; go on with
     the next provider.

When every title is done and Glassdoor did not stop, record
`jt run provider <run_id> glassdoor --status ok`, adding
`--detail "<titles with a title_problem>"` when there were any.

### What the reader does

- Search page:
  `https://www.glassdoor.com/Job/<place>-<title>-jobs-SRCH_IL.0,<n>_IN<id>_KO<a>,<b>.htm?fromAge=<days>`,
  where `fromAge` is the smallest of 1, 3, 7, 14, or 30 days that covers the
  run's window (longer windows search without it and drop older postings).
- It presses the page's "Show more jobs" every 5 seconds until the button is
  gone, no new postings arrive, or 150 postings are listed. Glassdoor's
  sign-up prompt ("Never Miss an Opportunity") is closed with Escape or its
  close button; no sign-in option is ever chosen.
- The results come from the page's own data (its Next.js data,
  `searchResultsData.jobListings`, which also gives each posting's age),
  otherwise from a JSON-LD list of postings, the cards
  (`li[data-jobid]`), or links to posting pages (`/job-listing/…?jl=`), in
  that order. Postings under "Similar jobs" are never results.
- Each new posting's own page is loaded, 5 seconds apart; its fields come
  from the page's structured data (`JobPosting`).
- Pages are saved as `glassdoor-<n>.html` and the "Show more" responses as
  `glassdoor-<n>-more.json` in the capture folder (audit); drafts as
  `glassdoor-drafts-<n>.json`.

## Fields to extract

The reader fills in these fields; you never change them:

| Field | Source |
|---|---|
| external_id | Glassdoor's listing id (`jl=` in the link) |
| url | the posting's page, without tracking parameters |
| title, company, location | the posting's `JobPosting` data (`hiringOrganization`, address locality and region) |
| country | the profile's country (ISO code) |
| posted_at | `datePosted` |
| description | the `JobPosting` description, complete, as plain text: lines kept, spaces collapsed, never summarized or translated |
| contract_type | the site's attributes, only when they say it plainly ("Tiempo completo", "Full-time", "Part-time", "Contract"…) |

Hints in each draft, for you to read, never imported as they are:
`site_attributes` (Glassdoor's extracted attributes, such as "Permanente",
"Tiempo completo", "Modelo Híbrido"), `site_employment_type` (from the
posting data), and `site_salary` (a pay range the posting data states:
currency, min, max, unit). Start from them, check them against the title and
the description, and when they disagree follow the description and add a
flag saying so (in the panel language).

Your reading of each draft:

| Field | What to decide |
|---|---|
| work_mode | `remote`, `hybrid`, or `onsite`, from the title and the complete description; an attribute such as "Modelo Híbrido" supports it but is not enough alone; `null` when not stated |
| work_mode_detail | how the posting describes the arrangement when it says more than the mode, in the posting's language, close to its words, at most 200 characters; `null` otherwise |
| language | the posting's language (`es`, `en`…) |
| flags | doubts for the user, in the panel language: "work mode not stated" when it applies; a contract the description states when `contract_type` is empty; any other doubt |
| published_salary | when the description or `site_salary` states a pay figure for this job: `{min, max, currency, period, basis}` (a period its amount makes impossible, such as a monthly range shown "per hour", is corrected as the job-search skill says, with a flag); `null` otherwise. Glassdoor's estimated ranges on its own pages are not the posting's salary |

### Work mode

Decide it as for every site: only when the title or the description says so.
Words in a benefits list, in the company's general description, or about
technology ("hybrid cloud") do not count. When neither says where the work
is done, leave both `null` and add the flag "work mode not stated" (in the
panel language). Such a posting is never excluded for its work mode.

## Application form questions

Not visible without applying. Never click "Easy Apply", "Apply on employer
site", "Sign in to apply", or any apply link.

## Salary data

Glassdoor publishes the salaries its users report. **Start with the
posting's own company**; the market page (every company of the country mixed)
only supports, or fills in when the company has nothing.

### The company's own salaries (first)

1. **Titles.** `jt providers salary glassdoor --company "<company>" --title
   "<word>"`. It finds the company, opens its salaries in the profile's
   country, and lists the job titles its people reported: `titles`, each with
   `reports`, `latest`, `base_pay`, and `job_url`. With more than 10 titles
   (`titles_in_country`) it also filters them by `--title`: give the shortest
   word that names the role ("QA", "Product Owner"), up to three variants
   (`--title "QA" --title "Tester" --title "Calidad"`), tried until one has
   titles; those come first, then the most reported. Read the whole list and
   choose by meaning: no title equivalent to the posting's means the company
   has no data for it.
   - `choose_company`: several companies could be this one (or none has the
     exact name). Pick the one that is clearly the posting's (same name, many
     more `reviews`, a known parent such as "NTT DATA" for "NTT DATA Europe &
     Latam") and call again with `--employer <id>`; it is remembered. **When
     you cannot tell, do not guess**: record the company as checked without
     data and say why in `detail`.
   - No company in the posting ("Confidential", a recruiter): record it the
     same way, without any call.
2. **Reports.** Choose the title equivalent to the posting's (same role;
   prefer the same level, then more reports, then the latest), and call `jt
   providers salary glassdoor --company "<company>" --title "<that title>"
   --job-url "<its job_url>"`. It returns `reports` one by one (pay,
   `experience`, `city`, `date`), how many are `too_old` (18 months), and
   `evidence_by_experience`: one draft per experience band.
3. **Choose the band** that fits the posting's level and the years it asks
   for: less than 1 and 1–3 years for a junior, 1–3 and 4–6 for a mid level,
   4–6 and 7–9 for a senior, unless the posting states its years. Use "all
   experience" only when no band fits, and say so. Add `basis` (gross),
   `level` (the posting's), and `posting_id`, and store it with `jt salary
   evidence add -` (it already has `"scope": "company"`). Read `warnings` ("only
   1 report", "wide range") and repeat them in the note.
4. Record the check: `{"source": "Glassdoor", "scope": "company", "found":
   true|false, "detail": "…"}`. A company answers for 60 days.

A visitor sees these figures blurred on the page; the reader takes them from
the page's own data, without any account.

### The market page (support)

1. `jt providers salary glassdoor --title "<title>"` (the profile's country;
   `--search-url` as in "Countries"). Use the title closest to the posting's
   level: Glassdoor has separate pages such as "Data Engineer" and "Senior
   Data Engineer". Give up to three titles, repeating `--title`; they are
   tried in that order until one page has data. In a Spanish-speaking
   country, give the posting's own title first and then its usual English
   equivalent (for example `--title "Jefe de Marca" --title "Brand
   Manager"`): salary pages are keyed by the title's words, and many Peruvian
   reports sit under the English title. Choose the variants yourself; keep
   the same level. The answer's `tried` lists every page opened.
2. With `"data": true`, the result holds an `evidence` draft: `source`,
   `url`, `amount_min`/`amount_max` (the 25th–75th percentile, Glassdoor's
   "most likely range"), `currency`, `period`, `sample_size` (reports shown),
   `observed_on` (the newest report date), `country`, and a `summary` with the
   median and the 10th–90th percentiles. The figures come only from the page's
   structured data, never from its text (the page's FAQ text names the wrong
   period).
3. Add what only you can decide: `basis` (Glassdoor reports gross pay),
   `level` (the seniority **the page's title names**; `"All levels"` when it
   names none, never the posting's level), and `posting_id` or
   `research`; check comparability (same country and level, similar work mode
   and industry); then store it with `jt salary evidence add -`.
4. With `"data": false` and no `throttled`, record that Glassdoor had no
   data for those titles among the sources you checked
   (`jt salary none … --checked`).
5. With `"throttled": true`, Glassdoor refused salary pages and is cooling
   down until `resume_after` (`minutes_left`). No page is opened before then,
   so do not call it again for other postings in the meantime. Glassdoor was
   **not checked**: do not list it in `--checked` as "no data". Tell the user
   when it can be tried again.

Salary pages are paced: at least 20 seconds between them, also from one
call to the next (each call is a new browser session that passes
Cloudflare's check again). A 429, a security page, or a 403 on a salary
page starts a salary cool-down: what the site's `Retry-After` asks, and at
least 15 minutes the first time, 30 the second, 60 from the third on; a page
that loads resets it. The pacing and the cool-down are kept in the user's
`provider-settings/glassdoor.json`. Before a cool-down starts, a throttle is
waited out within the call as for searches (see "Limits and etiquette");
waiting is the only answer to a refusal (no proxy, no changed browser, no
account).

## Limits and etiquette

- **Terms of use.** Glassdoor's terms (glassdoor.com/about/terms.htm; since
  July 2026 they name Indeed, Inc. as the operator) forbid collecting
  information by automated means and using robots, spiders, or scraping
  tools without prior written permission (as summarized by ConductAtlas on
  2026-11-18; the page itself is behind Cloudflare). The reader uses no
  account, but it is automated access and it gets past Glassdoor's automated
  check (Cloudflare) on purpose. The realistic consequence is that Glassdoor
  blocks requests from the user's IP address for a while. Tell the user this
  before they turn Glassdoor on.
- At least 5 seconds between page loads and clicks, also between one call and
  the next; at most 150 postings per title; each posting opened once per run.
- Read-only: never apply, save, follow, message, or sign in.
- **When Glassdoor asks to slow down** (a soft block, see "Stop conditions"),
  the reader waits and sends the same request again: as long as the site's
  `Retry-After` header says when it sends one, otherwise 10–20 seconds, then
  20–40 seconds. At most 3 tries per request, never more than 2 minutes per
  wait, at most 6 retries per call. If that does not clear it, Glassdoor cools
  down for 15 minutes (30 from the second time on, longer when the site asks)
  and the same run goes on after that, as many times as needed: a throttle
  never closes the site for the run. There is no way to end a cool-down early.
- Waiting is the only answer to a block: never a proxy, a different IP, a
  changed or rotating user agent or headers, an account, cookies, or a fresh
  browser identity to get past it.

### Stop conditions

**Soft blocks** (a throttle: the site asks to slow down):

- a page answers HTTP 429, or its title is a security check ("Security |
  Glassdoor", "Un momento…", "Just a moment…") that Scrapling did not pass.

A salary page that stays throttled after those waits answers
`{"data": false, "throttled": true, "resume_after": …}` and starts the
salary cool-down (see "Salary data"): record no Glassdoor evidence for that
title, and ask for no Glassdoor salary page before `resume_after`.

The reader waits and retries as stated in "Limits and etiquette". When the
throttle does not clear, it ends the call with `stopped.reason: throttled`
and `resume_after` (the time it may go on), keeps what was already read, and
records a cool-down on the run; calls before that time are refused without
any request (`provider_cooling`). The first call after it goes on in the
same run: a title already completed is not searched again, and postings
already opened are not opened again (a posting whose page was throttled is
opened then); the search page itself is loaded again.

**Hard blocks and errors.** The reader stops **all** Glassdoor work for the
rest of the run, keeps what was already read, records Glassdoor as failed
for the run, and refuses later calls in that run (`provider_stopped`) when:

- a page answers 403, or its title is a Cloudflare block page ("Attention
  Required!", "Access denied"), or a sign-in prompt does not close: reason
  `blocked`;
- the browser itself fails: reason `error`.

Nothing else stops Glassdoor. Problems with one title end only that title
(see "Search recipe"), however many titles have them.

A single posting without a readable description is skipped and listed in
`unreadable`; two in a row end that title (`title_problem`). A search page
that cannot be read is loaded once more, then ends that title
(`title_problem`). A search with no results ends that title (`no_results`)
and is never a problem. A "Show more jobs" response that does not parse is
counted (`show_more_unreadable`) and its cards are still read. Salary pages
never stop the run's search: they have their own cool-down (see "Salary
data").

## Known pitfalls

- Plain HTTP and a plain headless Chromium get 403 ("Security | Glassdoor").
- A visible Playwright browser loads one search per session; any second
  search, and "Show more jobs", get Cloudflare's check (Turnstile). That is
  why the reader uses Scrapling.
- Page 2 URLs (`…_IP2.htm`) repeat page 1 when logged out.
- Typing a country in Glassdoor's location box is not reliable for finding
  its id; use the table or a pasted search address.
- Some postings never show their description logged out (seen once in the
  study); they are skipped.
- The salary page's FAQ text called a monthly figure yearly; only the
  structured data is used.
- "Show more jobs" stopped offering more at 127 of 152 results in the study:
  `listed` can be smaller than `site_total`.
- A search with few or no results shows "had limited or no results, but
  similar jobs are listed below": the page's title can still say "1 … Job",
  while its data lists none and every card is under "Similar jobs" (seen on
  2026-11-18 with the installed Chrome; the markup was the usual one). The
  reader treats it as no results.
- Salary pages answered 429 ("Security | Glassdoor") when several were asked
  for back to back (2026-11-18); hence the salary pacing and cool-down.
