# 📦 Verified Pashto Resource Catalog

Catalog freshness is tracked in [resources/catalog/resources.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/resources.json)
via the `updated_on` field.

This page explains how Pashto resources are stored, validated, and published.

## 👀 What Counts as a Valid Resource?

- URL must resolve to the official page or canonical repository.
- Pashto support must be explicit (`Pashto`, `Pukhto`, `Pushto`, `Pakhto`, `ps`, `ps_af`, `pus`, `pbt_Arab`, `پښتو`).
- Resources where Pashto is only a side mention are rejected.
- Multilingual resources are accepted only when `pashto_evidence` is clear and strong.

## Intake exclusions

[Exclusions](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/exclusions.json) record alternate URLs and sources with insufficient evidence. The promotion CLI skips these URLs. Restore one by submitting evidence and removing its exclusion in the same pull request.

## Document a review

The legacy status `verified` means indexed. Search uses candidate markers to distinguish automated entries from standard entries. Neither label proves human review.

1. Download the review CSV from the [homepage](./). Pick one ID. Check matching titles against authors, DOIs, language subsets and versions before requesting a merge. A dataset and benchmark may share a URL legitimately.
2. Check the original publication. Add `license` and `license_url` together when available. Cite any split-specific exceptions in the summary. Leave unknown terms absent. Record `dialect`, `script`, `domain` and `access_type` only when documented.
3. Confirm a task suggestion against the source before adding it to `tasks`. Search suggests tasks from title phrases only when the assigned list is empty.
4. For a human assessment, add an optional `review` object with `reviewer` (public handle), `date` (YYYY-MM-DD), `evidence_url` (public review or run card) and `stage`. Use `reviewed` for relevance checks, `evaluated` for a documented experiment and `reproduced` for independent confirmation. Do not infer review from the resource ID.
5. Regenerate the views, run the schema checks and submit a pull request. For a correction without code, open a [resource issue](https://github.com/Musawer1214/pashto-language-resources/issues/new?template=resource_addition.md) with the existing ID.

## 🧱 Structured Data Files

- Canonical JSON: [resources/catalog/resources.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/resources.json)
- Candidate feed: [resources/catalog/pending_candidates.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/catalog/pending_candidates.json)
- JSON schema: [resources/schema/resource.schema.json on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/resources/schema/resource.schema.json)
- Contract schemas: [resources/schema/ on GitHub](https://github.com/Musawer1214/pashto-language-resources/tree/main/resources/schema)

## 📚 Generated Resource Views

- Datasets: [../resources/datasets/README.md](../resources/datasets/README.md)
- Models: [../resources/models/README.md](../resources/models/README.md)
- Benchmarks: [../resources/benchmarks/README.md](../resources/benchmarks/README.md)
- Tools: [../resources/tools/README.md](../resources/tools/README.md)
- Papers: [../resources/papers/README.md](../resources/papers/README.md)
- Projects: [../resources/projects/README.md](../resources/projects/README.md)
- Code: [../resources/codes/README.md](../resources/codes/README.md)

## 🔎 Search Pages

- Technical search UI (non-paper): [search/index.html](search/index.html)
- Technical search payload: [search/resources.json](search/resources.json)
- Papers search UI: [papers/index.html](papers/index.html)
- Papers search payload: [papers/resources.json](papers/resources.json)
- Automation guide: [resource_automation.md](resource_automation.md)

## 🗂️ Workspace Mapping

- Data workspace: [data/README.md on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/data/README.md)
- ASR workspace: [asr/README.md on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/asr/README.md)
- TTS workspace: [tts/README.md on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/tts/README.md)
- Benchmarks workspace: [benchmarks/README.md on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/benchmarks/README.md)
- Applications workspace: [apps/desktop/README.md on GitHub](https://github.com/Musawer1214/pashto-language-resources/blob/main/apps/desktop/README.md)

## 🛠️ Maintenance Checklist

Before each release:

- Confirm links still resolve.
- Confirm Pashto support markers are still valid.
- Confirm license/usage terms remain compatible.
- Run:
  - `python scripts/validate_resource_catalog.py`
  - `python scripts/validate_repo_contracts.py --require-jsonschema`
  - `python scripts/generate_resource_views.py`
