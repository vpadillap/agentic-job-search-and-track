# Changelog

What each update brings, in plain words, newest first. One entry per change
merged into `main`. The agent reads it to tell you what an update brings
(`/update`); the last three lines of each entry are for it: the job or salary
sites the change adds, the one-time offers it brings, and anything you must do.

## 2026-12-30 · panel-fresh-files

Fixed
- After an update, the panel could keep showing its old screens even when you reloaded the page, because the browser reused its saved copy. The browser now checks for new files every time, so a normal reload is enough.

Providers: none
Offers: none
Action: restart the panel once, then reload its page with Ctrl + Shift + R.

## 2026-12-30 · show-published-salary

Fixed
- The salary a company publishes in its posting is now visible everywhere. The Applications board showed only the agent's suggestion; each row now also says "published" with the company's range. In Search, a posting's detail always shows the published range, even when there is no suggestion.

Providers: none
Offers: none
Action: none.

## 2026-12-23 · salary-period-from-context

Changed
- A salary a site shows with an impossible period is kept now. Indeed and Glassdoor sometimes show a monthly range as "per hour" (for example "S/ 3,500–5,500 per hour"), and the agent used to record no salary. When the amount leaves no doubt, it now records the salary as monthly and adds a note saying what the site said. The amount and currency are never changed, and figures like "S/ 1" are still not taken as salaries.

Providers: none
Offers: none
Action: none.

## 2026-12-23 · getonbrd-salary-currency

Fixed
- Get on Board salaries are kept now. Its job data gives the range without the currency, so the agent could not record it and the salary was lost (also in your tracked jobs). Each posting's own page does state it (for example USD per month, gross): the agent now reads it there and keeps the salary.

Providers: none
Offers: none
Action: none for new searches. Postings stored before this keep their note about the missing currency.

## 2026-12-22 · indeed-republished-dates

Fixed
- Indeed republishes postings: a job first published a month ago shows again as "3 days ago". The agent used the first date and dropped those jobs as older than your window (7 of 12 cards in one search). It now uses the latest date, the one Indeed shows, and notes when the job was first published.
- The "possible duplicate" mark no longer repeats a site: when a site lists the same job twice, it says so once with a count, for example "LinkedIn in this search (2 postings)".

Providers: none
Offers: none
Action: to bring in the Indeed postings dropped before, search Indeed again (a new search, or ask the agent to repeat Indeed's titles).

## 2026-12-22 · panel-provider-status

Fixed
- The Profile & agent board showed how each job site went in the last search that was closed, so a search left open (as most are, while you continue it later) never updated it: every site could say "skipped" with an old date. It now shows each site's result from the newest search that has one, open or closed.

Providers: none
Offers: none
Action: none.

## 2026-12-22 · split-talent-networks

Changed
- The talent networks are now 13 separate job sites instead of one: FullStack, Jobsity, Howdy, Talently, BEON.tech, Coderio, Blue Coding, Silver.dev, DevSavant, ioet, VAIRIX, Wizeline, and Azumo. You turn each one on or off on its own, so a company whose jobs do not suit you can be switched off without losing the others.
- Talently and Coderio publish titles in English and in Spanish: the agent now searches your titles there under both names. The other eleven publish in English.
- When one of them does not answer or asks to slow down, only that one pauses and the search goes on; if its answer stops making sense (the site changed), only that one is closed for the search and the agent tells you.

Providers: fullstack, jobsity, howdy, talently, beon, coderio, bluecoding, silverdev, devsavant, ioet, vairix, wizeline, azumo
Offers: none
Action: to use them, ask the agent to turn on the ones you want (each is off until you do).

## 2026-12-22 · add-provider-talent-networks

Added
- A new job source, **Talent networks**: the open jobs of 13 companies that find IT people in Latin America and place them with companies in other countries: FullStack, Jobsity, Howdy, Talently, BEON.tech, Coderio, Blue Coding, Silver.dev, DevSavant, ioet, VAIRIX, Wizeline, and Azumo. Their jobs are often not on the big job sites.
- Each company is read through the public data its own pages use, with no account. Its list is read once per search and reused for every title, so later titles take a second.
- Only jobs open to your country are kept: those that name it, one of its cities, Latin America, or the world, or that say only "remote". A company that does not answer is tried again on the next title and never stops the others.

Providers: none
Offers: none
Action: none: the same day each company became its own job site (see split-talent-networks above).

## 2026-12-22 · indeed-sign-in-is-a-pause

Fixed
- Indeed is no longer closed for the whole search when it shows its sign-in page instead of results. That page is Indeed asking a visitor to slow down: it comes and goes (5 of 27 pages in one search, with normal pages right after). Now the agent waits and loads the page again, and if it stays, Indeed pauses (15 minutes, then 30) and the same search goes on.
- The same page on one of a title's extra searches is also waited out instead of ending that title at once.

Providers: none
Offers: none
Action: a search still open in which Indeed was closed for a sign-in page can go on: ask the agent to continue it.

## 2026-12-21 · never-close-on-throttle

Fixed
- LinkedIn is never closed for the whole search again. When it asks to slow down, sends the agent to its sign-in page, or the connection fails, it pauses (15 minutes, then 30 each time) and the same search goes on where it was, as many times as needed.
- Each call to a site has its own retries. Before, the retries of the first call were spent for the whole search, so after a pause a single warning was enough to pause again.
- The other sites are not closed either for asking to slow down, however many times they do.

Providers: none
Offers: none
Action: a search still open in which LinkedIn was closed can go on: ask the agent to continue it.

## 2026-12-21 · rework-salary-research (correction)

Fixed
- The salary research now starts with the posting's own company: on Glassdoor it opens the company, filters its salaries by your country, and reads what its people reported for that job, with their years of experience, city, and date. Until now it only searched the job title in the whole country, although it was meant to look at the company first.

Changed
- A suggestion that rests only on the market has low confidence. Wide ranges, and pages that mix junior and senior pay, no longer carry a suggestion.

Providers: none
Offers: none
Action: ask the agent to research again the salaries of the postings you care about; the suggestions stored before did not look at the company.

## 2026-12-21 · remoterocketship-work-modes

Fixed
- Remote Rocketship also brings hybrid and onsite jobs when your profile accepts them. Before, it only looked for remote ones.
- Postings on JazzHR (`applytojob.com`) are read again: their address was taken for an application form. This also improves the web search of company sites.

Providers: none
Offers: none
Action: none

## 2026-12-21 · slow-linkedin-pace

Changed
- LinkedIn is read more slowly: 12 seconds between requests instead of 5, because it was asking the agent to slow down after a few postings. Each title takes longer, with fewer pauses expected.

Providers: none
Offers: none
Action: none

## 2026-12-17 · deepen-linkedin-paging

Changed
- LinkedIn titles with many results are read in parts of about 4 minutes. The first postings reach the panel without waiting for the whole title.

Fixed
- A LinkedIn search that is cut off halfway no longer loses the postings it had read: the next call reads them again.

Providers: none
Offers: none
Action: none

## 2026-12-17 · add-provider-remoterocketship

Added
- Remote Rocketship as a job site: it collects remote jobs from companies' careers pages. The agent uses its public list to find the newest postings for your country and worldwide, and reads each one at the company's own page, so you get the original text and the direct link to apply. No account is needed. Its terms forbid automated access, so it may block your connection for a while.

Changed
- LinkedIn reads up to 100 results per title instead of 30.

Fixed
- Postings on Workable are read again: the agent took a normal page for a block. This also improves the web search of company sites.
- A search that is cut off halfway no longer loses the company-site postings it had already read.

Providers: remoterocketship
Offers: none
Action: turn it on in /setup or in the panel if you look for remote jobs.

## 2026-11-25 · download-file-names

Changed
- Resumes and cover letters you download from the Applications tab are named after you and the job, so you can tell them apart: `Your Name - J0007.docx` for the resume and `Your Name - J0007 - Cover letter.docx` (or `Carta de presentación` when the letter is in Spanish). Cover letters now download as Word documents. The files the agent keeps are not renamed.
- A posting that does not say its work mode shows one orange "Work mode not stated" chip, which you click to set it. The separate orange note under the title is gone, and once you set the mode the chip looks like the other conditions.

Added
- "Remove from tracking" on each application, for a posting you tracked by mistake. The panel asks first; the application and its documents are deleted, and the posting goes back to the search results.
- `/setup` asks for your full name once, to name the documents you download; it is also protected by the privacy guard.

Providers: none
Offers: none
Action: tell the agent your full name ("set my full name to …", or /setup, privacy step) so your downloads carry it; until then they are named by the job id.

## 2026-11-20 · job-search-location-filter

Changed
- The search filters by city: a posting in another city than yours (Arequipa when you search in Lima) is filtered out, also when it does not say whether it is remote, onsite, or hybrid. Districts count as part of their city (San Isidro is Lima); a region with the city's name does not (Huaral is not Lima). When the city cannot be told, the posting stays with a note.
- A posting that does not say it is remote is treated as having some office time. If you accept remote only, it is filtered out with that reason.
- On a page with several searches of the same day, each job site shows its latest result and when it was last searched, instead of an earlier failure.

Added
- Restore a filtered-out posting from "See filtered out and why": it comes back to the results and is never filtered again. It is scored with the pending work (or by the search, if it is still running).

Providers: none
Offers: none
Action: none

## 2026-11-20 · job-search-live-results

Changed
- Search results reach the panel while the search goes on: each batch of postings is filtered and scored right away, so you can start reviewing and tracking postings long before a long search ends. Postings still being scored show "Scoring…", and the search summary shows how many sites are done, how many postings are scored, and when a paused site resumes.
- A site that asks the agent to slow down no longer holds up the others: the agent goes on with the rest and comes back to it when its pause ends.
- The agent uses at most 3 helpers at the same time, however many titles and sites you have, so a large search does not use up your usage limit.

Providers: none
Offers: none
Action: none

## 2026-11-19 · fix-salary-sources-without-country

Fixed
- Before your profile has a country, the diagnosis no longer asks for the tools of every salary source; once the country is set, it checks only the sources of that country.

Providers: none
Offers: none
Action: none

## 2026-11-19 · salary-sources-always-on

Changed
- Salary sources are no longer switched on or off: the agent uses the ones that serve each posting's country (Glassdoor, Indeed, Computrabajo, Payscale, Talent.com) and installs what they need. The job-site switches are only about searching postings.

Providers: none
Offers: none
Action: none

## 2026-11-19 · add-provider-computrabajo

Added
- Computrabajo is a job site in Peru, Mexico, Colombia, Chile, Argentina, and Ecuador. Republished postings count (a company that republishes is still hiring), with their first publication date noted; confidential postings are read too.

Providers: computrabajo
Offers: none
Action: turn it on in /setup (job sites) if you search in one of those countries

## 2026-11-19 · add-changelog

Added
- This changelog: every update says here, in plain words, what it adds, changes, or fixes.
- Ask "is it worth updating?": the agent answers from the changelog. After an update, it offers to turn on each new job site and to search it right away, alone or with the day's full search.

Providers: none
Offers: none
Action: none

## 2026-11-19 · rework-salary-research

Added
- The suggested salary is now the agent's analysis: it looks at everything available (what the posting offers, the offers you received and the salaries other postings published, with each company's industry and size), searches only what is missing, and explains its range in a short note.
- The salary column shows the salary the posting offers and the range to ask for, with how many sources of each kind support it; the detail lists every source and what was set aside and why.
- Salary pages of Indeed (every country), Computrabajo (Peru, Mexico, Colombia, Chile, Argentina, Ecuador), Payscale, and Talent.com as salary sources, each switched off until you turn it on.
- Market research is reused for the same role, level, and country for 30 days, whatever the company, so the same searches are not repeated.

Changed
- One source can be enough when it is about the same company or from your own history; market data alone still needs two.
- The currency of the salaries you asked for and were offered starts from the most likely one (the posting's, your profile's, the country's) instead of PEN; any currency can be typed.

Providers: computrabajo, payscale, talent
Offers: none
Action: none

## 2026-11-19 · improve-table-layout

Changed
- The Search and Applications tables fit the screen from 1,280 pixels up; on narrower screens secondary columns move into the row's detail, and on a phone each row becomes a card.
- "Already applied" and "Dismiss" are compact icon buttons; the link to the posting sits under the company.

Providers: none
Offers: none
Action: none

## 2026-11-19 · group-searches-by-day

Added
- Searches made on the same day are shown on one page, with their counts added up and each posting once. When you search again on a later day in the same chat, the agent asks whether to join it to the earlier one.

Providers: none
Offers: group-searches-by-day
Action: none

## 2026-11-19 · add-self-update

Added
- Ask "update the project" (or `/update`): the agent tells you what is new, and with your yes brings it and leaves everything working, without touching your data.

Providers: none
Offers: none
Action: none

## 2026-11-19 · fix-python-on-windows

Fixed
- On Windows, the privacy check no longer fails when `python` is only the Microsoft Store's shortcut; setup installs Python itself when needed.

Providers: none
Offers: none
Action: none

## 2026-11-19 · fix-provider-glassdoor

Fixed
- Glassdoor searches and salary pages work again where they had returned nothing (for example Peru, commercial and marketing titles).

Providers: none
Offers: none
Action: none

## 2026-11-19 · retry-soft-blocks

Changed
- When a site asks to slow down, the search waits and tries again instead of giving up on that site for the whole search.

Providers: none
Offers: none
Action: none

## 2026-11-19 · end-title-on-page-error

Fixed
- One odd page on a job site no longer stops that site for the rest of the search: only that title is skipped.

Providers: none
Offers: none
Action: none

## 2026-11-19 · fix-browser-install-windows

Fixed
- On Windows inside the Claude desktop app, the sites read with a browser session (Indeed, Glassdoor, Bumeran) start their browser correctly after installing it.

Providers: none
Offers: none
Action: none

## 2026-11-19 · deepen-agentic-search

Changed
- The web search for companies' own careers pages searches more widely, reads pages built with JavaScript, and helps job seekers outside tech.

Providers: none
Offers: none
Action: none

## 2026-11-18 · update-docs-for-release

Changed
- The README and guides describe everything the project does, in English and Spanish.

Providers: none
Offers: none
Action: none

## 2026-11-18 · improve-skill-invocation

Added
- You can ask in plain words, in English or Spanish ("busca trabajo de esta semana"), instead of typing a command.

Providers: none
Offers: none
Action: none

## 2026-11-18 · add-provider-contribution

Added
- Add a job site the project does not cover yet with `/add-provider`; once it works for you, the agent can offer it to the project.

Providers: none
Offers: none
Action: none

## 2026-11-18 · add-provider-getonbrd

Added
- Get on Board as a job site (Latin America and remote), through its public API.

Providers: getonbrd
Offers: none
Action: none

## 2026-11-18 · add-provider-agentic-search

Added
- A web search for openings on companies' own careers pages, which remembers the companies it finds.

Providers: agentic-search
Offers: none
Action: none

## 2026-11-18 · add-provider-greenhouse

Added
- Greenhouse as a job site, through its public job-board API for each company.

Providers: greenhouse
Offers: none
Action: none

## 2026-11-18 · add-provider-glassdoor

Added
- Glassdoor as a job site and as a source of salary reports.

Providers: glassdoor
Offers: none
Action: none

## 2026-11-18 · add-provider-coverage

Added
- Job sites are global or local; setup offers the global ones and those of your country, and the panel lets you filter them by country.

Providers: none
Offers: none
Action: none

## 2026-11-17 · first release

Added
- Setup, job search with scoring and salary evidence, application tracking, document preparation, the learning loop, seasons, and the local panel; LinkedIn, Indeed, and Bumeran Perú as job sites.

Providers: linkedin, indeed, bumeran
Offers: none
Action: none
