# provider-talent-networks Specification

## Purpose

Reading the open jobs of talent networks (companies that place IT people from Latin
America with companies in other countries) through their public data, logged out,
each company's list once per run, never stopping the provider for one company.

## Requirements

### Requirement: Talent networks are read through their public data
The provider SHALL read each listed talent network only through the public
data its own pages use, or the public data of the job board it uses, over
plain HTTP, without an account. It SHALL NOT sign in, open a candidate area,
apply, or send anything to a company.

#### Scenario: Reading a title
- **WHEN** a run searches "Data Engineer"
- **THEN** the reader reads every listed company's open jobs and drafts those whose title matches

#### Scenario: A posting's text is on its own page
- **WHEN** a matching FullStack or Howdy job is inside the window and not stored yet
- **THEN** the reader opens that job's own data for its text, and no other job's

### Requirement: Each company's list is read once per run
A company's list SHALL be requested at most once per run when it answered, and
kept in the capture folder for the run's later titles.

#### Scenario: A second title
- **WHEN** a second title is searched in the same run
- **THEN** no list is requested again and the summary says each list came from the kept copy

### Requirement: Only postings open to the user's country are kept
A posting SHALL be kept when its country codes include the profile's country,
or, without codes, when where it is open names the country, one of its cities,
its region, or the whole world, or says nothing beyond "remote". It SHALL be
dropped as `other_country` when it names only other places. A country without
place words SHALL be refused with `missing_country` until the user gives them
with `--place-words`, which are saved.

#### Scenario: Another country only
- **WHEN** a posting is open only in "Buenos Aires" and the profile is in Peru
- **THEN** it is not drafted and counts as `other_country`

#### Scenario: Remote without a place
- **WHEN** a posting says only "Remote"
- **THEN** it is drafted, and the agent reads its text for where the company hires

### Requirement: A company problem never stops the provider
A company that fails, answers something unreadable, or keeps asking to slow
down after the retries SHALL be skipped for that call, listed in
`companies_failed`, and tried again on the next call; the other companies SHALL
be read. Only when no company answered at all SHALL the call end with a
cool-down; the provider SHALL NOT be recorded as failed for it.

#### Scenario: One company throttles
- **WHEN** one company answers 429 after every retry
- **THEN** the others are read, the provider stays open, and that company is tried on the next call

#### Scenario: The network is down
- **WHEN** no company answers
- **THEN** the call ends with `stopped.reason: throttled` and a cool-down, and the same run goes on after it

### Requirement: Requests are paced per site
Two requests to the same host SHALL be at least the provider's
`min_seconds_between_requests` apart; requests to different hosts SHALL NOT
wait for each other.

#### Scenario: Two pages of one company
- **WHEN** FullStack's second page follows its first
- **THEN** the reader waits at least 5 seconds between them, and a request to another company right after does not wait
