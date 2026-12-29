"""Refresh structured search facts from public, identity-checked publisher endpoints."""
import json
import re
from datetime import date
from http.client import HTTPException
from pathlib import Path
from urllib.parse import quote

from scripts.catalog_identity import canonical_url, title_key
from scripts.daily_catalog import fetch
from scripts.source_checks import Citation, Hold

CATALOG = Path("resources/catalog/resources.json")
OUTPUT = Path("resources/catalog/publisher_metadata.json")


def endpoint(row):
    url = canonical_url(row["url"])
    hf = re.fullmatch(r"https://huggingface.co/(?:(datasets|spaces)/)?([\w-]+/[\w.-]+)", row["url"].rstrip("/"), re.ASCII)
    if hf and hf[2].split("/")[-1] not in (".", ".."):
        return "hf", f"https://huggingface.co/api/{hf[1] or 'models'}/{hf[2]}"
    gh = re.fullmatch(r"https://github.com/([\w-]+/[\w.-]+)(?:/tree/[\w./-]+)?", url, re.ASCII)
    if gh and gh[1].split("/")[-1] not in (".", ".."):
        return "github", "https://api.github.com/repos/" + gh[1]
    zen = re.fullmatch(r"https://doi.org/10\.5281/zenodo\.(\d+)", url)
    if zen:
        return "zenodo", "https://zenodo.org/api/records/" + zen[1]
    doi = re.fullmatch(r"https://doi.org/(10\.\d{4,9}/[a-z0-9._;()/:-]+)", url)
    if doi and row["category"] == "paper":
        return "crossref", "https://api.crossref.org/works/" + quote(doi[1], safe="/")
    if re.fullmatch(r"https://arxiv.org/abs/\d{4}\.\d{4,5}", url):
        return "arxiv", url
    s2 = re.fullmatch(r"https://www.semanticscholar.org/paper/([a-f0-9]{40})", url)
    if s2:
        return "s2", "https://api.semanticscholar.org/graph/v1/paper/" + s2[1] + "?fields=title,authors,year,venue,externalIds,publicationDate"
    fig = re.fullmatch(r"https://(?:figshare\.mq\.edu\.au|kilthub\.cmu\.edu)/articles/[^/]+/[^/]+/(\d+)(?:/(\d+))?", url)
    if fig:
        return "figshare", "https://api.figshare.com/v2/articles/" + fig[1] + ("/versions/" + fig[2] if fig[2] else "")
    kg = re.fullmatch(r"https://www.kaggle.com/datasets/([\w-]+/[\w-]+)", url, re.ASCII)
    if kg:
        return "kaggle", "https://www.kaggle.com/api/v1/datasets/view/" + kg[1]
    if re.fullmatch(r"https://opendata\.uni-halle\.de/+handle/\d+/\d+", url):
        return "halle", url.replace("//handle/", "/handle/")
    if re.fullmatch(r"https://openalex\.org/W\d+", url):
        return "openalex", url.replace("openalex.org", "api.openalex.org/works")
    return None


def stamp(value):
    """Preserve source precision. Never fill missing months or days."""
    if isinstance(value, list):
        value = "-".join(f"{part:02}" for part in value)
    text = str(value).split("T")[0].replace("/", "-")
    if not re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", text):
        return None
    try:
        date.fromisoformat(text + "-01" * (2 - text.count("-")))
        return text
    except ValueError:
        return None


def strings(value):
    items = value if isinstance(value, list) else [value]
    return list(dict.fromkeys(s.strip() for s in items if isinstance(s, str) and 0 < len(s.strip()) <= 160))[:30]


def count(value):
    return type(value) is int and 0 <= value <= 2**53 - 1


def dataset_info(info):
    # Multiple configurations may overlap. Never sum them or call a global count Pashto-only.
    if not isinstance(info, dict):
        return {}
    rows = info.get("splits")
    if not isinstance(rows, list) or not rows:
        return {}
    splits = {s["name"]: s["num_examples"] for s in rows if isinstance(s, dict)
              and isinstance(s.get("name"), str) and re.fullmatch(r"[\w.-]{1,60}", s["name"])
              and count(s.get("num_examples"))}
    if len(splits) != len(rows) or len(rows) > 30 or not count(sum(splits.values())):
        return {}
    return {"rows": sum(splits.values()), "splits": splits}


def files(names):
    allowed = {"parquet", "csv", "jsonl", "tsv", "wav", "flac", "mp3", "arrow", "pdf",
               "safetensors", "gguf", "onnx", "pt", "bin", "zip", "tar", "py", "ipynb", "model"}
    return sorted({name.rsplit(".", 1)[-1].lower() for name in names} & allowed)


def parse(row, kind, data):
    url = canonical_url(row["url"])
    facts = {}
    if kind == "hf":
        if data["id"].casefold() != "/".join(url.split("/")[-2:]).casefold() or data.get("private"):
            return {}
        card = data.get("cardData") or {}
        facts.update(created=stamp(data.get("createdAt")), updated=stamp(data.get("lastModified")),
                     owner=data["id"].split("/")[0], library=data.get("library_name") or data.get("sdk") or card.get("sdk"),
                     activities=strings(data.get("pipeline_tag")) or strings(card.get("task_categories")),
                     base_models=strings(card.get("base_model")), datasets=strings(card.get("datasets")),
                     metrics=strings(card.get("metrics")), formats=files(f["rfilename"] for f in data.get("siblings", [])))
        if row["category"] in ("dataset", "benchmark") and len(card.get("configs") or []) <= 1:
            facts.update(dataset_info(card.get("dataset_info")))
    elif kind == "github":
        if data["full_name"].lower() != "/".join(url.split("/")[3:5]).lower() or data.get("private"):
            return {}
        facts.update(created=stamp(data.get("created_at")), updated=stamp(data.get("pushed_at")),
                     owner=data["owner"]["login"], programming=data.get("language"),
                     topics=strings(data.get("topics")), archived=data.get("archived"))
    elif kind == "figshare":
        if str(data["id"]) != endpoint(row)[1].split("/articles/")[1].split("/")[0]:
            return {}
        facts.update(published=stamp(data.get("published_date")), updated=stamp(data.get("modified_date")),
                     authors=strings([a["full_name"] for a in data["authors"]]), doi=data.get("doi"),
                     version=str(data.get("version") or ""), formats=files(f["name"] for f in data.get("files", [])))
    elif kind == "kaggle":
        if data["ref"] != url.split("/datasets/")[1]:
            return {}
        facts.update(updated=stamp(data.get("lastUpdated")), owner=data["ref"].split("/")[0],
                     authors=strings(data.get("creatorName")), formats=files(f["name"] for f in data.get("files", [])))
    elif kind in ("arxiv", "halle"):
        parser = Citation()
        parser.feed(data.decode("utf8"))
        m = parser.meta
        if title_key(m["citation_title"][0]) != title_key(row["title"]):
            return {}
        facts.update(published=stamp(m["citation_date"][0]), authors=strings(m["citation_author"]), venue="arXiv" if kind == "arxiv" else None)
    elif kind == "s2":
        if not url.endswith("/" + data["paperId"]) or title_key(data["title"]) != title_key(row["title"]):
            return {}
        facts.update(published=stamp(data.get("publicationDate")) or stamp(data.get("year")),
                     authors=strings([a["name"] for a in data["authors"]]), venue=data.get("venue"),
                     doi=(data.get("externalIds,publicationDate") or {}).get("DOI"))
    elif kind == "zenodo":
        if url != "https://doi.org/10.5281/zenodo." + str(data["id"]):
            return {}
        meta = data["metadata"]
        facts.update(published=stamp(meta.get("publication_date")), updated=stamp(data.get("updated")),
                     authors=strings([a["name"] for a in meta.get("creators", [])]), version=meta.get("version"),
                     formats=files(f["key"] for f in data.get("files", [])), doi=data.get("doi"))
    elif kind == "openalex":
        if url not in ((data.get("doi") or "").lower(), data.get("id")):
            return {}
        facts.update(doi=(data.get("doi") or "").removeprefix("https://doi.org/"), published=stamp(data["publication_date"]),
                     authors=strings([a["author"]["display_name"] for a in data["authorships"]]),
                     venue=((data.get("primary_location") or {}).get("source") or {}).get("display_name"))
    elif kind == "datacite":
        if url != "https://doi.org/" + data["id"].lower():
            return {}
        meta = data["attributes"]
        issued = next((d["date"] for d in meta.get("dates", []) if d.get("dateType") == "Issued"), None)
        facts.update(doi=data["id"], published=stamp(issued) or stamp(meta.get("publicationYear")),
                     authors=strings([a["name"] for a in meta.get("creators", [])]), version=meta.get("version"))
    elif kind == "crossref":
        work = data["message"]
        if url != "https://doi.org/" + work["DOI"].lower():
            return {}
        facts.update(doi=work["DOI"], published=stamp(work["published"]["date-parts"][0]),
                     authors=strings([" ".join(filter(None, (a.get("given"), a.get("family") or a.get("name"))))
                                      for a in work.get("author", [])]), venue=(work.get("container-title") or [None])[0])
    return {k: v for k, v in facts.items() if (v or v == 0) and
            (not isinstance(v, str) or len(v) <= 240) and
            (k not in {"owner", "version", "library", "programming", "doi", "venue"} or isinstance(v, str))}


def refresh(rows, metadata, today, get=fetch, budget=24):
    supported = []
    new = set()
    for row in rows:
        ident = row["id"]
        if metadata.get(ident, {}).get("url") != row["url"]:
            metadata[ident] = dict(url=row["url"], added=today.isoformat())
            new.add(ident)
        source = endpoint(row)
        if source:
            supported.append((row, source))
    # Rotate missing records and rotate older entries, even when one service is down.
    additions, fresh, backlog = [], [], []
    for row, source in supported:
        prior = metadata.get(row["id"], {})
        if row["id"] in new:
            additions.append((row, source))
        elif not prior.get("checked"):
            fresh.append((row, source))
        elif (today - date.fromisoformat(prior["checked"])).days >= 30:
            backlog.append((row, source))
    paused = set()
    for group, limit in [(additions, len(additions)), (fresh, budget), (backlog, budget // 2)]:
        if not group:
            continue
        offset = today.toordinal() % len(group)
        for row, (kind, api) in (group[offset:] + group[:offset])[:limit]:
            if kind in paused:
                continue
            try:
                raw = get(api)
                fields = parse(row, kind, raw if kind in ("arxiv", "halle") else json.loads(raw))
                prior = metadata[row["id"]].get("facts", {})
                if any(prior.get(k) and not fields.get(k) for k in ("published", "created")):
                    continue
                if fields:
                    metadata[row["id"]].update(checked=today.isoformat(), provider=kind, facts=fields)
            except (OSError, HTTPException, ValueError, KeyError, IndexError, AttributeError, TypeError, Hold) as exc:
                if getattr(exc, "code", None) in (403, 429):
                    paused.add(kind)
                print(row["id"], type(exc).__name__, getattr(exc, "code", ""))
    return metadata


if __name__ == "__main__":
    rows = json.loads(CATALOG.read_text(encoding="utf8"))["resources"]
    prior = json.loads(OUTPUT.read_text(encoding="utf8")) if OUTPUT.exists() else {}
    result = refresh(rows, prior, date.today())
    OUTPUT.write_text(json.dumps(dict(sorted(result.items())), ensure_ascii=False, indent=2) + "\n",
                      encoding="utf8", newline="\n")
