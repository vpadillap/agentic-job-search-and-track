## Context

`talent-networks` read 13 companies in one call, skipping a failing company
and pausing only when none answered. As separate providers, each call reads
one company, and the run's provider machinery (status, cool-downs, capture
files) applies to each.

## Decisions

- **One module, 13 registry entries.** The companies share pacing, saving,
  country matching, and drafting; only the list reader differs per kind
  (Lever, Ashby, ...). `readers.TALENT_NETWORKS` lists the ids, `READERS`
  points each to the module, and `readers.read` passes `company=<id>`. No
  private-reader or CLI change is needed: `--place-words` stays the only
  option.
- **Ids.** The company keys become provider ids; `silver` becomes `silverdev`
  so the id reads as the company. External ids drop the `<company>:` prefix,
  since the provider already says which company it is.
- **Failures.** With one company per provider there is no "skip it and go on
  with the others". A pause (cool-down) covers what is likely temporary: no
  answer, 5xx, 429 after the retries. An unexpected answer (404, data without
  a job list, unreadable JSON) means the site changed: `Stop("error")` closes
  the provider for the run and sets `site_may_have_changed`, like other
  readers. A posting whose own page fails is listed in `unreadable` and the
  rest go on; a throttle there pauses the provider.
- **Title languages** are written in each provider file's recipe, which the
  job-search skill follows per provider. From the lists read on 2026-12-22:
  Talently and Coderio mix English and Spanish titles; the other eleven are in
  English.
- **Place words** are saved per provider (`provider-settings/<id>.json`), the
  workspace contract's path for reader settings; the agent passes the words
  the user gave once to each provider that asks.

## Risks / Trade-offs

- More providers to enable one by one → the CHANGELOG action says so, and the
  setup skill already lists every provider.
- The companies studied and not added are recorded in the archived
  `add-provider-talent-networks` change, not repeated in 13 files.
