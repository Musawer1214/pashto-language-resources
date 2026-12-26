"""Append only independently checked, task-specific discoveries to the daily catalog."""

import json
import re
from pathlib import Path
from urllib.request import urlopen

from scripts.generate_resource_views import suggested_tasks
from scripts.promote_candidates import promote_candidates
from scripts.resource_quality import normalized_title

ROOT = Path("resources/catalog")
LANGUAGE = re.compile(r"\b(?:pashto|pushto|pakhto|pukhto|پښتو|پشتو)\b", re.I)
PIPELINES = {"automatic-speech-recognition": "asr", "text-to-speech": "tts",
             "translation": "mt", "text-generation": "llm", "fill-mask": "nlp"}


def fetch(url):
    with urlopen(url, timeout=12) as response:
        if response.status != 200 or response.geturl() != url:
            return b""
        return response.read(2_000_000)


def checked(row, get=fetch):
    """Allow only constrained source paths. Reconstruct fields rather than trusting feed HTML."""
    title, url = row["title"], row["url"]
    category, source = row["category"], row["source"]
    if not row["id"].startswith("candidate-") or row["status"] != "candidate":
        return None
    if not LANGUAGE.search(normalized_title(title)) or len(title) > 220:
        return None
    if not re.fullmatch(r"[\w .,:;!?+()'’–—/-]+", title):
        return None
    tasks = suggested_tasks({"title": title})
    extra = {}
    if source == "arxiv" and category == "paper":
        if not re.fullmatch(r"https?://arxiv\.org/abs/\d{4}\.\d{4,5}(v\d+)?", url) or not tasks:
            return None
        url = url.replace("http:", "https:")
        page = get(url).decode("utf-8")
        if normalized_title(title) not in normalized_title(page):
            return None
        evidence = "The arXiv paper title identifies Pashto and a research topic."
    elif source == "huggingface" and category in ("dataset", "model"):
        if not re.fullmatch(r"[\w-]+/[\w.-]+", title, re.ASCII):
            return None
        if not LANGUAGE.search(normalized_title(title.split("/")[1])):
            return None
        path = "datasets/" if category == "dataset" else ""
        if url != "https://huggingface.co/" + path + title:
            return None
        card = json.loads(get(f"https://huggingface.co/api/{category}s/{title}"))
        if card.get("id") != title or card.get("private") is not False or card.get("gated") is not False:
            return None
        if not any(s.get("rfilename","").endswith((".safetensors", ".bin", ".gguf", ".parquet",
                                                   ".csv", ".jsonl", ".tsv", ".wav", ".zip"))
                   for s in card.get("siblings", [])):
            return None
        meta = card.get("cardData") or {}
        languages = meta.get("language", [])
        if isinstance(languages, str):
            languages = [languages]
        license_id = meta.get("license")
        if "ps" not in languages or not isinstance(license_id, str) or not re.fullmatch(
            r"(apache-2\.0|mit|cc0-1\.0|cc-by(-sa)?-4\.0)", license_id
        ):
            return None
        pipeline = PIPELINES.get(card.get("pipeline_tag"))
        if pipeline:
            tasks = [pipeline]
        if not tasks:
            return None
        extra = dict(license=license_id, license_url=url, access_type="open")
        evidence = "The public Hugging Face card identifies Pashto (ps) and declares a license."
    else:
        return None
    return dict(id=row["id"], title=title, url=url, category=category, source=source,
                status="candidate", summary=evidence, primary_use="Check source for " + ", ".join(tasks),
                tasks=[], tags=["pashto", category, "candidate"],
                pashto_evidence=dict(evidence_text=evidence, evidence_url=url, markers=["pashto"]), **extra)


def update(catalog, feed, exclusions, get=fetch):
    seen = {normalized_title(r["title"]) for r in catalog["resources"]}
    added = []
    for row in feed["candidates"]:
        title = normalized_title(row["title"])
        if title in seen:
            continue
        try:
            candidate = checked(row, get)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue  # Incomplete responses stay in the review artifact.
        if not candidate:
            continue
        new, _ = promote_candidates(catalog, {"candidates": [candidate]}, excluded_urls=exclusions)
        if new:
            seen.add(title)
            added.extend(new)
        if len(added) == 5:
            break
    return added


if __name__ == "__main__":
    path = ROOT / "resources.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    pending = json.loads(Path("daily-feed.json").read_text(encoding="utf-8"))
    blocked = json.loads((ROOT / "exclusions.json").read_text(encoding="utf-8"))
    additions = update(catalog, pending, tuple(r["url"] for r in blocked))
    if additions:
        path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Daily additions: {len(additions)}. Source errors: {len(pending.get('errors', []))}.")
