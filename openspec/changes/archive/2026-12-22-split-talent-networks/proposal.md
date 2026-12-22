## Why

The talent networks were added as one provider ("Talent networks") that read
13 companies. The project owner wants each company as its own provider: a
company whose jobs do not suit the user, or that turns out to only collect
other sites' postings, can then be switched off or removed alone, and each
provider file can say how to search it (Talently and Coderio publish titles in
English and in Spanish; the others in English).

## What Changes

- **BREAKING** The `talent-networks` provider is removed. Each company becomes
  its own provider with its own file: `fullstack`, `jobsity`, `howdy`,
  `talently`, `beon`, `coderio`, `bluecoding`, `silverdev`, `devsavant`,
  `ioet`, `vairix`, `wizeline`, `azumo`. Each is off until the user enables it.
- One shared reader module still reads them all
  (`core/readers/talent_networks.py`); the reader registry routes each id to
  it with its company. Drafts carry the company's id as `provider` and the
  company's own id as `external_id` (no prefix, no `site_network`).
- Each provider keeps its own capture files, place words
  (`provider-settings/<id>.json`), cool-downs, and status.
- Failure policy per provider: no answer, a server error (5xx), or still
  throttled after the retries pause it (a cool-down, never a closure); an
  answer that is not what the reader expects (another 4xx, data without a job
  list) closes it for the run with `site_may_have_changed`.
- The Talently and Coderio files tell the agent to search each title in
  English and in Spanish.
- Docs: README job-site tables (one row per company, en/es),
  `providers/agentic-search.md` domains, `AGENTS.md`, `CHANGELOG.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-talent-networks`: each talent network is its own provider; the
  failure policy is per provider.

## Impact

- `src/jobtracker/core/readers/talent_networks.py`, `readers/__init__.py`.
- `providers/talent-networks.md` removed; 13 provider files added.
- `tests/test_talent_networks_reader.py` rewritten.
- A workspace that enabled `talent-networks` (released the same day, off by
  default) keeps a harmless row for an id no longer listed; the user enables
  the companies they want.
