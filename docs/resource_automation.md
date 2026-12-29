# 🤖 Resource Automation

This project uses automation to keep Pashto, Pukhto, and Pushto AI resources current without lowering quality.

## Daily publishing

Discovery is scheduled for 04:17 UTC (09:17 Pakistan time). A second trigger at 12:17 UTC catches missed runs. Both check the latest report on main and skip dates already processed. GitHub may delay either trigger. A manual run with `daily` enabled bypasses the date check.

The daily job runs tests, verifies the original catalog is unchanged, and compares every addition with the live decision report. It pushes the validated commit by fast-forward only if main still matches the checkout. Community contributions continue through pull requests. The growth chart uses dated catalog snapshots, including corrections. The initial series comes from the last catalog revision for each recorded update date since 12 October 2026.

Optional Actions secrets `S2_API_KEY` and `DATAVERSE_API_TOKEN` enable authenticated discovery. Without credentials the job uses public endpoints and discloses fallbacks. An empty fallback means no qualifying results were returned.

### Metadata maintenance

Daily publication adds task-specific descriptions. For a separate refresh of existing records run `python -m scripts.enrich_catalog` and regenerate the views. Inspect the diff before submitting. Only explicit publisher license declarations on the supported list and known pipeline tags can fill missing fields. Topics inferred from titles in older entries remain suggestions. The refresh never sets access rights.

### Search metadata and dates

The daily job runs `python -m scripts.publisher_metadata` before generating views. It keeps publication decisions separate from [search metadata](../resources/catalog/publisher_metadata.json). The initial import used public Hugging Face, GitHub, Zenodo, DataCite, Crossref, OpenAlex, Semantic Scholar, arXiv, Figshare and Kaggle records. The importer checks identifiers before adding fields and does not execute repository code or download weights or datasets.

- Newly added supported records are checked on intake. Each daily run also rotates through up to 24 missing records and 12 entries last checked at least 30 days ago. Temporary failures keep prior data. Unsupported sources keep the regular catalog fields.
- The date filter uses publication date, then repository creation date. A year alone stays a year. Update dates may reflect file or code changes. Added dates come from the first catalog revision containing the ID or the initial scheduled import for new entries. They never determine publication order.
- File types indicate listed files, including auxiliary scripts. Row counts describe reported dataset splits and may include languages other than Pashto. Configurations are never summed. Publisher tasks are searchable separately from editorial task tags and title suggestions.

### Reading the report

Select a count to filter decisions or select it again to reset. The [health dashboard](./#health) shows the latest checked feed and a snapshot of catalog metadata. Download [the JSON report](health.json) to see scores, per-candidate reasons, source coverage, alternate URLs and historical flags. Candidate links are unreviewed. A flag requests investigation and does not establish that an entry is invalid. The historical pass is offline and never removes a record.

Scores measure available evidence, not scientific quality. Language support contributes 25 points (22 for multilingual coverage, 8 for related, 0 for incidental). Publisher identity adds 10, access 10, content 15, documentation 10, license or bibliographic citation 10, task 10, metadata 5 and a revision identifier 5. A score of 80 is necessary but cannot override a failed check. Eligible records are sorted by score then ID. There is no numerical publication limit.

- **Publish** requires verified evidence, category checks, a task and a unique identity.
- **Missing data / on hold** holds incomplete records, possible versions and unsupported sources. Scores below 40 stay visible for review when evidence is scarce. Hard exclusions cover duplicate identities, blocked URLs and invalid inputs.
- **Retry** identifies failed or incomplete publisher responses. Scheduled runs retain public identifiers in the health report until an item qualifies or is excluded.

### Automatic rechecks

No manual approval is required for daily additions. The workflow retries temporary publisher failures after 1, 2, 4 and then 7 days. It revisits missing evidence after 7, 14 and then 30 days. Each run picks up to 20 additional due records alongside fresh discoveries, checks publisher evidence again, and publishes all entries that pass. An entry remains unpublished while required evidence is missing. Rechecks never carry over an earlier score, license or approval.

### Source requirements

- arXiv requires matching citation title, author and date. DOI papers from Crossref, DataCite, OpenAlex or Semantic Scholar need a matching Crossref publication, Pashto abstract, authors and year. Update notices go to review. This cannot rule out every retraction.
- Zenodo deposited files must match the publication, software or dataset category. Check the declared license, access, description and citation. Different versions of the same concept are flagged where identifiers are available.
- GitHub requires an active original repository, recognized license, Pashto README with usage instructions and a nontrivial source file. Stars are irrelevant. Code is never executed.
- Hugging Face requires a public ungated repository, explicit language tag and supported license. Neural models need weights and configuration or GGUF. A documented KenLM binary or ARPA model can qualify as a language model. Documented tokenizer files qualify as tools. CSV-only model repositories require review. Datasets need a recognized data file. A multilingual title is acceptable when confirmed by the publisher.
- Kaggle datasets require matching publisher metadata, a public record, a recognized license, explicit Pashto documentation and at least one nonempty recognized data file in the file inventory. License information comes from the publisher. Inspect original upstream terms before reuse.
- Semantic Scholar uses one bulk search across spelling variants. If the service fails, Crossref provides alternative coverage. Harvard Dataverse search falls back to the DataCite index for Harvard DOI prefix 10.7910. The feed records the fallback provider and result count. An empty fallback has no confirmed matches and does not establish that the primary service is working.
- Other sources and archive-only data stay in review. The system never infers Pashto support from geography alone. File checks use publisher inventories, not content downloads.
- DOI, arXiv and Zenodo aliases share canonical identities. Ambiguous similar titles go to review. Prior hard removals are filtered before scoring. Discovery caches responses within a run, respects rate limits and stops repeating blocked Dataverse and Semantic Scholar queries.

Replay an archived feed from the repository root without changing the catalog. The command reads public publisher metadata.

```bash
python -m scripts.daily_catalog --feed daily-feed.json --dry-run --report replay.json
```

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
