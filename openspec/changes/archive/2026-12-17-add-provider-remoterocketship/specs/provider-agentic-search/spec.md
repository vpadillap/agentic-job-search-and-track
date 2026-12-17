## MODIFIED Requirements

### Requirement: Refusals are respected
When a host answers `401`, `403`, `429`, or a page that
is only a security check, the reader SHALL
stop requesting that host for the rest of the run, SHALL NOT retry it with a
browser or another identity, and SHALL report it as refused. When the
refusing host is a job board, the agent SHALL offer the user to add it as a
provider instead of reading it here.

#### Scenario: Job board refuses plain requests
- **WHEN** a national job board with no provider file answers `403` to the reader
- **THEN** the reader makes no further request to that host in the run, reports it as refused, and the agent offers to add the board with `/add-provider`

#### Scenario: Normal page with a captcha script
- **WHEN** a posting's page loads a captcha script and shows the posting's own title or text
- **THEN** it is not taken as a refusal and the host stays in use

## ADDED Requirements

### Requirement: Interrupted calls lose nothing
A posting read by a call that ended before writing its drafts SHALL be read
again by the next call that receives its link.

#### Scenario: Call cut off
- **WHEN** a reader call is cut off after reading a posting and before writing its drafts file
- **THEN** a later call in the same run with the same link drafts that posting

### Requirement: Workable postings are read from their public data
The reader SHALL read a Workable posting from the public data its own page
loads, with every location the posting lists.

#### Scenario: Workable link
- **WHEN** the agent passes `https://apply.workable.com/example-co/j/ABC123`
- **THEN** the reader drafts that posting with its complete description and all its locations
