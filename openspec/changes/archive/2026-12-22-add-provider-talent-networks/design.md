## Context

The study is in the proposal. Each talent network publishes a short list (1
to 60 jobs), complete with text, through a public source: its own app's data,
or the public data of a job board (Lever, Ashby, Teamtailor, Greenhouse,
Workable). The project already has readers that call public APIs over plain
HTTP with pacing, throttle handling, and drafts (`getonbrd.py`,
`greenhouse.py`).

## Goals / Non-Goals

**Goals:** every open job of these companies that matches a title, is inside
the window, and is open to the user's country, imported with its own text.

**Non-Goals:** candidate accounts, applying, Turing's AI-training tasks, job
boards that collect other sites (another model), getting past an incomplete
certificate chain.

## Decisions

### D1. One provider, a list of companies
`COMPANIES` names each company, how it is read (`kind`), and its board name or
address. Adding a company of a known kind is one line; a new kind is one
function that returns normalized jobs.

### D2. Lists are read once per run
The normalized list goes to `talent-networks-list-<company>.json` in the
capture folder. Later titles of the run read it from there. Only a matching
posting whose text is on its own page (FullStack, Howdy) costs a request.

### D3. The reader matches titles and decides the country
Titles with `common.title_matches`. Country: Jobsity's codes must include the
profile's country; otherwise a posting is kept when it names the country, a
city, the region, or the world, or says nothing beyond "remote"; it is
dropped when it names only other places. Words come from the provider file's
table, or `--place-words` (saved), as for Greenhouse. FullStack's filter uses
the first place word, the country's English name.

### D4. Failures stay with their company
A request that fails, an unreadable answer, or a site still asking to slow
down after the retries skips that company for the call (`companies_failed`)
and leaves it unkept, so the next call tries it again. When no company
answered at all, the call ends with a cool-down (`throttled`), never a
failure.

### D5. Pacing per site
Five seconds between two requests to the same host; different hosts do not
wait for each other. A first title costs about 25 requests and two minutes.

## Risks / Trade-offs

- [The companies' own app data can change without notice] → a company whose
  answer is not what the reader expects is reported in `companies_failed`, and
  the others go on.
- [Many postings say only "remote"] → kept; the agent reads the text and flags
  where the company really hires.
