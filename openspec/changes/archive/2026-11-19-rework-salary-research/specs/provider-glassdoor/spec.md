## ADDED Requirements

### Requirement: Salaries of the posting's company
The Glassdoor provider SHALL read, logged out, the salaries reported for one
company in the profile's country: the job titles matching a word, and the
reports of one title with pay, years of experience, city, and date. It SHALL
return company evidence per experience band from reports no older than 18
months, SHALL NOT guess between several companies with the name, and SHALL NOT
return figures of another country. It SHALL share the pacing and the cool-down
of the other salary pages.

#### Scenario: Company with reports
- **WHEN** the agent asks for a company's "QA" salaries in Peru and then for one of the titles listed
- **THEN** it receives that title's reports one by one and one evidence draft per experience band, with scope company

#### Scenario: Two companies with the same name
- **WHEN** the search lists two companies with the posting's company name
- **THEN** no salary page is opened and the agent receives both to choose from

#### Scenario: Old reports
- **WHEN** every report of the title is older than 18 months
- **THEN** no evidence is returned and the answer says why
