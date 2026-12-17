## MODIFIED Requirements

### Requirement: Pacing and stop conditions
The provider SHALL wait at least 5 seconds between LinkedIn requests,
including between separate calls of the reader in the same run, SHALL read at
most 10 result pages per target title, fewer when a page has fewer than 10
postings or none, and SHALL open a posting's page at most
once per job id per run, only for postings published inside the run's window
and not already stored by an earlier run. A throttling response (HTTP 429 or
999) SHALL be handled by the provider-throttling policy: waiting and repeating
the request, then a cool-down after which the same run resumes. It SHALL stop
all LinkedIn requests for the rest of the run on a redirect (never followed)
or a sign-in page instead of results, and record the provider as blocked with
what happened. Postings already imported in that run are kept, and any later
call of the reader in that run SHALL be refused. A call of the reader SHALL
also be refused, without sending any request, while another call for the same
run is still running. It SHALL also stop, with reason `error`, when the
network fails. A search page with no results SHALL mean no postings for that
title and nothing else. A search page with job ids but no readable cards SHALL
be loaded once more after the pacing wait; if it is still unreadable, or if
two postings in a row in a title have no description, that is a title problem:
it SHALL end only that title, keep the postings already read for it, state the
problem in the reader's summary, leave the provider unrecorded as failed, and
let the next title be read normally. Title problems SHALL NOT stop the
provider, however many titles have them. When the same problem has ended every
title that read anything in the run (two at least), the summary SHALL say the
site may have changed.

#### Scenario: Throttled mid-run
- **WHEN** LinkedIn answers HTTP 429 while the second title is being searched and keeps answering 429 after the retries
- **THEN** no further LinkedIn request is sent until the cool-down ends, the postings from the first title remain, and the second title resumes in the same run after the cool-down

#### Scenario: Throttle that clears
- **WHEN** LinkedIn answers HTTP 429 once and the repeated request after the wait succeeds
- **THEN** the reader goes on with the title without a cool-down

#### Scenario: Login redirect
- **WHEN** a request is redirected to a login or sign-up page
- **THEN** the provider stops and is recorded as blocked, without following the redirect

#### Scenario: Calling again after a block
- **WHEN** the reader is called for another title in a run where LinkedIn was blocked
- **THEN** it sends no request and answers that LinkedIn is stopped for this run

#### Scenario: Posting already stored
- **WHEN** the guest search lists a posting that an earlier run already stored
- **THEN** its page is not opened again and the posting is recorded as seen in this run

#### Scenario: Calls in parallel
- **WHEN** the reader is called for a second title while the call for the first title of the same run is still running
- **THEN** the second call is refused without sending any request, and the agent is told to read the titles one at a time

#### Scenario: Pacing across calls
- **WHEN** the reader is called for the next title right after the previous call ended
- **THEN** its first request is sent at least 5 seconds after the last request of the previous call

#### Scenario: Titles with no results
- **WHEN** three titles in a row have no results
- **THEN** each is reported with no postings, nothing is retried, no title problem is recorded, and LinkedIn goes on with the next title

#### Scenario: Unreadable results page read on retry
- **WHEN** a title's search page has job ids but no readable cards, and the same page loaded again after the pacing wait has them
- **THEN** the title is read normally and the summary counts one retry

#### Scenario: One title's results page stays unreadable
- **WHEN** a title's search page has job ids but no readable cards, also on the retry
- **THEN** that title ends with its postings so far, the summary states the problem, LinkedIn is not recorded as failed, and the next title is read normally

#### Scenario: The same problem on every title
- **WHEN** every title read so far ends with the same title problem
- **THEN** every title is still tried, LinkedIn is not stopped, and from the second such title on the summary says the site may have changed

#### Scenario: Network failure
- **WHEN** a LinkedIn request fails at the network level
- **THEN** LinkedIn stops for the run with reason `error`, as before

#### Scenario: Paging to the last page
- **WHEN** a title's search inside the window has 47 postings
- **THEN** the reader reads five result pages, the fifth with 7 postings, and reads no sixth page

#### Scenario: Page limit
- **WHEN** a title's ten result pages all have 10 postings
- **THEN** the reader reads no eleventh page and the summary says the limit was reached

#### Scenario: A long title over several calls
- **WHEN** a call's time budget is spent before a title's results end
- **THEN** the call ends after the page it was reading, its drafts are written, the summary says the title has more to read, and the next call for the same title goes on from there without opening any posting a second time in the run

#### Scenario: A call cut off
- **WHEN** a call is cut off before writing its drafts
- **THEN** the next call for that title reads again the pages and postings of the lost call, and nothing that earlier calls drafted

### Requirement: Drafts for the agent's reading
For each target title, the system's LinkedIn reader SHALL write a drafts file
in the run's capture folder with one import record per new posting: the fixed
fields (job id, canonical link, title, company, location, country,
publication date, complete description as plain text, seniority, contract
type) filled in, and the fields that need the agent's reading (work mode,
work-mode detail, language, flags, published salary) left empty. It SHALL
print a short summary with the path of that file, what it did, and whether
the title has more result pages to read in a later call. The agent
SHALL read the drafts and give its reading of each one; it SHALL NOT parse
LinkedIn pages itself.

#### Scenario: One title read
- **WHEN** the agent runs the reader for "Senior Data Engineer" in a run
- **THEN** a drafts file with one record per new posting is written in the run's capture folder, and the summary gives its path and the numbers of pages read, postings found, postings outside the window, postings already seen, and new postings

#### Scenario: The agent only reads
- **WHEN** the drafts file has been written
- **THEN** the agent decides each posting's work mode, detail, language, flags, and stated salary from its title and description, and imports the drafts with those readings without retyping any description

#### Scenario: Calling again while there is more
- **WHEN** the summary says the title has more to read
- **THEN** the agent imports the drafts and runs the reader again for the same title, until the summary says there is no more
