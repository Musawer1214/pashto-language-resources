# 🤖 Resource Automation

This project uses automation to keep Pashto, Pukhto, and Pushto AI resources current without lowering quality.

## Daily publishing

At 04:00 UTC (09:00 Pakistan time) GitHub Actions checks for new resources. The start may be delayed. The daily job can merge up to five additions from its own run on main. It cannot approve community PRs or delete existing records. No qualifying records means no PR.

- arXiv papers must mention Pashto and a recognized topic in the title. The published title is checked again.
- Hugging Face models and datasets need a Pashto repository name, a public ungated card tagged ps, a recognized license, a task signal and a data or weight file.
- The job checks normalized titles, IDs, URLs and exclusions. It runs tests and validates the generated indexes before merging the exact commit. A changed main branch or blocked merge stops publication.
- Download the daily-review artifact from the workflow run within 14 days to inspect other candidates. The repository pending feed belongs to the separate manual review path.
- For a manual review PR leave the daily checkbox off. Select it on main to run the scheduled policy immediately. Disable Resource Sync in Actions to pause scheduling. Revert the merge PR to undo an update and add rejected URLs to the exclusion file.

## 🎯 What This Automation Does

- Finds new Pashto-relevant resources from trusted public endpoints.
- Keeps one canonical machine-readable catalog.
- Promotes only candidates that pass validation + deduplication.
- Generates two search payloads:
  - technical resources (non-paper)
  - papers/documentation resources

## 📁 Core Files

- Canonical verified catalog: [resources/catalog/resources.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/resources.json)
- Candidate feed: [resources/catalog/pending_candidates.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/pending_candidates.json)
- Catalog schema: [resources/schema/resource.schema.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/schema/resource.schema.json)
- Contract schemas: [resources/schema/ on GitHub](https://github.com/Musawer1214/pashto-language-resources/tree/main/resources/schema)
- Technical search export: [search/resources.json](search/resources.json)
- Papers search export: [papers/resources.json](papers/resources.json)

## 🧰 Scripts (Manual Use)

- Validate catalog: `python scripts/validate_resource_catalog.py`
- Validate catalog-adjacent contracts: `python scripts/validate_repo_contracts.py --require-jsonschema`
- Generate README + search outputs: `python scripts/generate_resource_views.py`
- Review existing resources: `python scripts/review_existing_resources.py`
- Discover new candidates: `python scripts/sync_resources.py --limit 20`
- Promote valid candidates: `python scripts/promote_candidates.py`
- Audit non-destructive quality signals: `python scripts/audit_resource_pipeline.py`
- Full cycle wrapper: `python scripts/run_resource_cycle.py --limit 25`

## Manual review mode

- CI workflow: `.github/workflows/ci.yml`
  - validates catalog
  - validates catalog-adjacent contracts
  - checks generated files
  - checks markdown links
  - runs tests
- Manually dispatched resource workflow with the daily option off
  - audits existing entries
  - discovers candidates
  - auto-promotes valid entries
  - regenerates views/search payloads
  - opens a PR for review

## 🔄 Promotion Flow (Simple)

1. Review current resources for stale links.
2. Sync candidates into `pending_candidates.json`.
3. Promote only high-confidence, valid, non-duplicate, reachable candidates.
4. Regenerate outputs and validate.
5. Review and merge.

## 📚 Related Guide

- Full runbook: [resource_cycle_runbook.md](resource_cycle_runbook.md)

## Quality Guardrails

- Existing resources are removed only with strong evidence: hard-missing HTTP status, deleted/unavailable page text, duplicate IDs/URLs, empty/contentless automated entries, or missing Pashto relevance when strict review is enabled.
- New candidates are auto-promoted only after the same URL probe rules pass. Empty pages, deleted records, and contentless repositories/datasets are left out for every source, not only GitHub.
- Removed resources are logged in `resources/catalog/removal_log.json`; future syncs skip candidates that match those blocked IDs or URLs so bad entries are not re-added by the daily workflow.
