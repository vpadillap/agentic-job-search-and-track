# provider-talent-networks Specification

## Purpose

Reading the open jobs of talent networks (companies that place IT people from Latin
America with companies in other countries), each one its own provider, through their
public data, logged out, each company's list once per run, pausing rather than closing
unless the site changed.

## Requirements

### Requirement: Talent networks are read through their public data
Each talent-network provider SHALL read its company only through the public
data its own pages use, or the public data of the job board it uses, over
plain HTTP, without an account. It SHALL NOT sign in, open a candidate area,
apply, or send anything to a company.

#### Scenario: Reading a title
- **WHEN** a run searches "Data Engineer" on `jobsity`
- **THEN** the reader reads Jobsity's open jobs and drafts those whose title matches, with `provider: jobsity`

#### Scenario: A posting's text is on its own page
- **WHEN** a matching FullStack or Howdy job is inside the window and not stored yet
- **THEN** the reader opens that job's own data for its text, and no other job's

### Requirement: Each company's list is read once per run
A company's list SHALL be requested at most once per run when it answered, and
kept in the capture folder (`<id>-list.json`) for the run's later titles.

#### Scenario: A second title
- **WHEN** a second title is searched on the same provider in the same run
- **THEN** the list is not requested again and the summary says `from: kept list`

### Requirement: Only postings open to the user's country are kept
A posting SHALL be kept when its country codes include the profile's country,
or, without codes, when where it is open names the country, one of its cities,
its region, or the whole world, or says nothing beyond "remote". It SHALL be
dropped as `other_country` when it names only other places. A country without
place words SHALL be refused with `missing_country` until the user gives them
with `--place-words`, which are saved for that provider.

#### Scenario: Another country only
- **WHEN** a posting is open only in "Buenos Aires" and the profile is in Peru
- **THEN** it is not drafted and counts as `other_country`

#### Scenario: Remote without a place
- **WHEN** a posting says only "Remote"
- **THEN** it is drafted, and the agent reads its text for where the company hires

### Requirement: Requests are paced per site
Two requests to the same host SHALL be at least the provider's
`min_seconds_between_requests` apart.

#### Scenario: Two pages of one company
- **WHEN** FullStack's second page follows its first
- **THEN** the reader waits at least 5 seconds between them

### Requirement: Each talent network is its own provider
Each talent network SHALL be its own provider with its own provider file,
switched off until the user enables it, so that the user can enable, disable,
or remove each one alone. Each provider's file SHALL say in which languages
titles are searched on it.

#### Scenario: Turning off one company
- **WHEN** the user disables `talently`
- **THEN** a run still searches the other enabled talent networks and not Talently

#### Scenario: A company with titles in two languages
- **WHEN** a run searches Talently for "Data Engineer"
- **THEN** its file tells the agent to search the Spanish name ("Ingeniero de Datos") in its own call too

### Requirement: A talent network pauses unless its site changed
A talent-network provider that does not answer, answers with a server error,
or keeps asking to slow down after the retries SHALL end the call with a
cool-down (`stopped.reason: throttled`) and SHALL NOT be recorded as failed
for it. An answer that is not what the reader expects (another error status,
data without a job list) SHALL close it for the run (`stopped.reason: error`)
with `site_may_have_changed`. Other talent-network providers SHALL NOT be
affected.

#### Scenario: A server error
- **WHEN** BEON.tech answers 500
- **THEN** `beon` pauses with a cool-down and, after it, the same run reads its list again

#### Scenario: The site changed
- **WHEN** BEON.tech answers 404 for its job list
- **THEN** `beon` is failed for the run with `site_may_have_changed`, and `jobsity` is still pending
