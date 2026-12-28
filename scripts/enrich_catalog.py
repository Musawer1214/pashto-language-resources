"""Fill missing publisher metadata. Leave ambiguous and conflicting values untouched."""
import json
import re
from http.client import HTTPException
from collections import Counter
from pathlib import Path

from scripts.catalog_descriptions import describe
from scripts.daily_catalog import fetch
from scripts.catalog_identity import canonical_url
from scripts.source_checks import Hold, PIPELINES, license_id


def publisher_fields(row, get=fetch):
    url = row["url"].rstrip("/")
    hf = re.fullmatch(r"https://huggingface.co/(?:(datasets|spaces)/)?([\w.-]+/[\w.-]+)", url, re.ASCII)
    gh = re.fullmatch(r"https://github.com/([\w.-]+/[\w.-]+)", url, re.ASCII)
    zen = re.fullmatch(r"https://doi.org/10\.5281/zenodo\.(\d+)", canonical_url(url))
    if zen:
        record = json.loads(get("https://zenodo.org/api/records/" + zen[1]))
        if str(record["id"]) != zen[1]:
            return {}
        terms = record["metadata"].get("license", {}).get("id")
        tasks = []
    elif hf:
        kind, name = hf.groups()
        api = f"https://huggingface.co/api/{kind or 'models'}/{name}"
        card = json.loads(get(api))
        if card["id"].lower() != name.lower() or card.get("private"):
            return {}
        meta = card.get("cardData") or {}
        terms = meta.get("license")
        labels = meta.get("task_categories") if kind == "datasets" else [card.get("pipeline_tag")]
        if not isinstance(labels, list):
            labels = [labels]
        tasks = sorted({PIPELINES[k] for k in labels if isinstance(k, str) and k in PIPELINES})
    elif gh:
        api = "https://api.github.com/repos/" + gh[1]
        repo = json.loads(get(api))
        if repo["full_name"].lower() != gh[1].lower() or repo.get("private"):
            return {}
        terms = (repo.get("license") or {}).get("spdx_id")
        tasks = []
    else:
        return {}
    changes = {}
    if tasks and not row.get("tasks"):
        changes["tasks"] = tasks
    if not row.get("license") and row.get("license_url", url) == url:
        try:
            changes.update(license=license_id(terms), license_url=url)
        except Hold:
            pass
    return changes


def enrich(rows):
    counts = Counter()
    for row in rows:
        if row["category"] == "paper" or (row.get("license") and row.get("tasks")):
            continue
        try:
            fields = publisher_fields(row)
        except (OSError, HTTPException, ValueError, KeyError, AttributeError, TypeError, Hold) as err:
            counts[type(err).__name__] += 1
            continue
        row.update(fields)
        counts.update(fields.keys())
    print(counts)


if __name__ == "__main__":
    path = Path("resources/catalog/resources.json")
    catalog = json.loads(path.read_text(encoding="utf-8"))
    enrich(catalog["resources"])
    for row in catalog["resources"]:
        describe(row)
    path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
