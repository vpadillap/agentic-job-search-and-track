# provider-remoterocketship Specification

## Purpose

Finding remote postings through Remote Rocketship's public list, logged out, and
reading each one at its original page, never from Remote Rocketship's text.

## Requirements

### Requirement: Remote Rocketship is used to find postings, logged out
The provider SHALL read only Remote Rocketship's public list for the title,
filtered by the given country together with "Worldwide", without an account,
and SHALL load the worldwide list alone as well only when every posting of the
first one is inside the run's window. It SHALL NOT sign in, use a member's
key, search with `keywords`, or open the site's job pages or `/api`.

#### Scenario: Searching a title
- **WHEN** a run searches "Product Owner" for a profile in Peru
- **THEN** the reader loads the list for that title in Peru and Worldwide once and takes its postings' original links

#### Scenario: Full list
- **WHEN** all the postings of the first list are inside the run's window
- **THEN** the reader also loads the worldwide list for that title, and no other

#### Scenario: Filter dropped by the site
- **WHEN** the site answers without applying the country or the title asked for
- **THEN** no posting of that answer is read and the title ends with a problem that says which filter failed

### Requirement: Postings come from their original page
Each posting SHALL be read at the original link, and its link, title, company,
location, date, and complete description SHALL come from there. Text written
by Remote Rocketship SHALL NOT be imported.

#### Scenario: Original readable
- **WHEN** a listed posting links to the company's careers page and that page can be read
- **THEN** the posting is drafted with that page's link and verbatim description

#### Scenario: Original not readable
- **WHEN** the original refuses the reader or is gone
- **THEN** the posting is not imported and the summary lists its link with the reason

### Requirement: Greenhouse originals are always read
A posting whose original is on Greenhouse SHALL be read through Greenhouse's
public API even when the Greenhouse provider is off. Links on the sites of
other providers SHALL be reported and not read.

#### Scenario: Greenhouse turned off
- **WHEN** a listed posting links to Greenhouse and the user has Greenhouse off
- **THEN** the posting is read and imported under Remote Rocketship

#### Scenario: Link on LinkedIn
- **WHEN** a listed posting links to LinkedIn
- **THEN** no request is made to it and the summary lists its link

### Requirement: Incomplete results are reported
The reader SHALL say when a title may have more postings inside the run's
window than the listing shows to visitors.

#### Scenario: Whole listing inside the window
- **WHEN** the oldest posting shown is still inside the run's window
- **THEN** the summary says the title may have more postings

### Requirement: Throttles and blocks
A throttle or a security check that is not passed SHALL follow the shared
provider-throttling policy. A block SHALL end the provider for the rest of the
run and SHALL be reported.

#### Scenario: Blocked
- **WHEN** the list answers `403` without a security check
- **THEN** no further page of the site is requested in that run and the report says so

### Requirement: Terms-of-use risk is stated
The provider file SHALL state that the site's terms prohibit automated browser
sessions and that the user's IP address may be blocked.

#### Scenario: Before turning it on
- **WHEN** the user is about to turn the provider on
- **THEN** the agent tells them that risk first
