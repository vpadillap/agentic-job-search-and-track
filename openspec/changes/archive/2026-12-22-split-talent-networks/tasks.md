## 1. Split

- [x] 1.1 Shared module reads one company per call; failure policy per provider
- [x] 1.2 Registry: `TALENT_NETWORKS`, one entry per company, `company` passed by `readers.read`
- [x] 1.3 Thirteen provider files (Talently and Coderio: titles in English and Spanish); remove `providers/talent-networks.md`
- [x] 1.4 Tests rewritten per provider, including the CLI route and the failure policy

## 2. Docs

- [x] 2.1 README job-site tables (en/es), `providers/agentic-search.md`, `AGENTS.md`
- [x] 2.2 `CHANGELOG.md` entry; the earlier entry no longer names a removed provider

## 3. Wrap-up

- [x] 3.1 A real search in a temporary workspace with a few of the providers
- [x] 3.2 `ruff check .`, the tests, privacy guard, `openspec validate split-talent-networks --strict`
