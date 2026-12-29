---
license: apache-2.0
language:
- ps
- en
tags:
- pashto
- pukhto
- pushto
- asr
- tts
- nlp
- machine-translation
- language-resources
- low-resource-languages
- speech-recognition
---

# Pashto Language Resources

![Pashto Language Resources — د پښتو ژبې سرچینې](docs/pashto.svg)

[**Explore the hub**](https://musawer1214.github.io/pashto-language-resources/) · [**Search resources**](https://musawer1214.github.io/pashto-language-resources/search/) · [**Find papers**](https://musawer1214.github.io/pashto-language-resources/papers/) · [**Campus guide**](community/campus.md) · [**Suggest a resource**](https://github.com/Musawer1214/pashto-language-resources/issues/new?template=resource_addition.md)

An open catalog of Pashto datasets, models, papers and benchmarks. Find a source, check the evidence for Pashto support and follow the original publisher’s terms.

<div dir="rtl" lang="ps">

د پښتو ژبې لپاره د معلوماتو ټولګې، ماډلونه او څېړنیزې مقالې ومومئ.

[د سرچینو لټون](https://musawer1214.github.io/pashto-language-resources/search/) · [څېړنیزې مقالې](https://musawer1214.github.io/pashto-language-resources/papers/) · [ژباړه](https://musawer1214.github.io/pashto-language-resources/search/?q=ژباړه)

</div>

### اردو

[پشتو زبان کے وسائل](https://musawer1214.github.io/pashto-language-resources/?lang=ur) · [لغت](https://musawer1214.github.io/pashto-language-resources/search/?lang=ur&q=لغت) · [تحقیقی مقالات](https://musawer1214.github.io/pashto-language-resources/papers/?lang=ur)

## Start with a question

| I want to… | Explore | Go deeper |
| --- | --- | --- |
| 🎙️ Transcribe speech | [Speech recognition](https://musawer1214.github.io/pashto-language-resources/search/?task=asr) | [ASR guide](docs/pashto_asr.md) |
| 🔊 Generate speech | [Text to speech](https://musawer1214.github.io/pashto-language-resources/search/?task=tts) | [TTS guide](docs/pashto_tts.md) |
| 📖 Read scanned text | [OCR research](https://musawer1214.github.io/pashto-language-resources/papers/?task=ocr) | [Datasets](docs/pashto_datasets.md) |
| 🌐 Translate text | [Translation](https://musawer1214.github.io/pashto-language-resources/search/?q=translation) | [Research papers](https://musawer1214.github.io/pashto-language-resources/papers/?q=translation) |
| 📊 Compare systems | [Benchmarks](benchmarks/README.md) | [Score ASR predictions](asr/scoring.md) |

## How to read a result

**Discovery → validation → publication → documented review**

An automated check can publish a record. The legacy \`verified\` status means it passed catalog checks. A documented human review includes a reviewer, date and evidence. Suggested tasks come from titles. Check the original source for licensing and dataset coverage.

[Browse by category](resources/README.md) · [Catalog rules](docs/resource_catalog.md) · [Review queue](https://musawer1214.github.io/pashto-language-resources/search/?license=Unknown)

## Compare published models

[Explore the interactive results](https://musawer1214.github.io/pashto-language-resources/#compare) · [Download scores](docs/comparisons.json)

The speech table covers read Pashto on FLEURS and follows [Rahman, Table 4](https://arxiv.org/pdf/2612.20675v1#page=11). The OCR table covers 10,000 synthetic images from [PsOCR, Table 4](https://arxiv.org/html/2505.10055v2). Both display WER and CER as percentages. The authors ran these experiments. Training data, test sets and normalization vary, so compare systems only within each table.

## Use the data

After installing from this repository, use the Python client or browse the [static API manifest](docs/api/v1.json). Resolve the paths against its `base` field. The client returns a list of dictionaries. Omit `docs` to read the hosted indexes.

```python
from pashto_resources import search

for record in search(docs="docs", category="dataset", task="asr"):
    print(record["title"], record["url"])
```


[Full catalog](resources/catalog/resources.json) · [Technical JSON](https://musawer1214.github.io/pashto-language-resources/search/resources.json) · [Papers JSON](https://musawer1214.github.io/pashto-language-resources/papers/resources.json)

From a local checkout, list speech recognition resources with assigned tasks using Python.

\`\`\`python
import json
from pathlib import Path

catalog = json.loads(Path("resources/catalog/resources.json").read_text(encoding="utf-8"))
for item in catalog["resources"]:
    if "asr" in item.get("tasks", []):
        print(item["title"], item.get("license", "unknown"), item["url"])
\`\`\`

## Repository Map

- `resources/`: verified external resources and generated category indexes.
- `docs/`: GitHub Pages content, search pages, and project documentation.
- `data/`: normalization seeds and dataset workflow notes.
- `asr/`: speech recognition notes and future baseline workspace.
- `tts/`: text-to-speech notes and future baseline workspace.
- `benchmarks/`: result schemas and evaluation templates.
- `scripts/`: validation, sync, promotion, and generation tools.

<details>
<summary><strong>Local setup and validation commands</strong></summary>


Install the project from the repository root:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Useful checks:

```bash
python scripts/validate_resource_catalog.py
python scripts/generate_resource_views.py
python scripts/validate_repo_contracts.py --require-jsonschema
python scripts/check_links.py
python -m pytest -q
```

</details>

## Find resources by date and purpose

Dates appear beneath the title in both grid and list views. Filter by publication or repository creation year, then sort by newest or oldest. An update or a recent catalog addition does not change a resource’s place in that order.

- [Explore Parquet files](https://musawer1214.github.io/pashto-language-resources/search/?format=parquet) or [find the Noor corpus by author and source](https://musawer1214.github.io/pashto-language-resources/search/?q=Noorullah%20Wikipedia).
- [Browse recent papers](https://musawer1214.github.io/pashto-language-resources/papers/?sort=newest) and search by author, venue or DOI.

## How Updates Work

[Catalog health](https://musawer1214.github.io/pashto-language-resources/#health) · [Decision report](docs/health.json) · [Filtering policy](docs/resource_automation.md)

The catalog has both manual review and automation:

- Daily GitHub Actions discover new candidates and automatically recheck held records.
- Every qualifying addition publishes automatically, with no daily publication cap.
- Bad or empty resources are filtered out before promotion.
- Valid, non-duplicate resources can be promoted into `resources/catalog/resources.json`.
- Generated category pages and search payloads are rebuilt from the catalog.

More detail is in [docs/resource_cycle_runbook.md](docs/resource_cycle_runbook.md).

## Contributing

Thanks to [Aziz0346](https://github.com/Musawer1214/pashto-language-resources/pull/71) for contributing the [1,000-word sample](https://zenodo.org/records/25469680) and [Pushto Dictionary](https://pushtodictionary.com/). CC BY 4.0 applies to the sample only. The full lexicon is proprietary.

Start with one record. Check a missing license, add a Pashto search term or link a paper to its dataset. Include the original source in your issue or pull request. You can suggest a resource from your browser without installing Python.

- Contribution guide: [CONTRIBUTING.md](CONTRIBUTING.md)
- Community communication: [community/COMMUNICATION.md](community/COMMUNICATION.md)
- Resource addition guide: [docs/resource_catalog.md](docs/resource_catalog.md)

## Project References

- Purpose: [PROJECT_PURPOSE.md](PROJECT_PURPOSE.md)
- Roadmap: [ROADMAP.md](ROADMAP.md)
- Citation metadata: [CITATION.cff](CITATION.cff)
- Hugging Face mirror: [Musawer14/pashto-language-resources](https://huggingface.co/Musawer14/pashto-language-resources)
- Release notes index: [docs/releases/README.md](docs/releases/README.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)

## License

This project is released under the Apache 2.0 license. See [LICENSE](LICENSE). External resources retain their own terms.
