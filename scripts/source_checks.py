"""Verify candidates against public publisher metadata. No downloads or code execution."""

import base64
import json
import re
from html.parser import HTMLParser
from urllib.parse import quote

from scripts.catalog_identity import canonical_url, title_key
from scripts.generate_resource_views import suggested_tasks

LANGUAGE = re.compile(r"\b(pashto|pushto|pakhto|pukhto|پښتو|پشتو)\b", re.I)
CODES = {"ps", "pus", "pbt", "pbu", "pst", "ps_af", "pbt_arab", "ps_pk"}
REGION = re.compile(r"\b(orakzai|yousafzai|yusufzai|waziri|kandahari|peshawari|afridi|khattak)\b", re.I)
LICENSES = {"apache-2.0", "mit", "cc0-1.0", "cc-by-4.0", "cc-by-sa-4.0",
            "bsd-2-clause", "bsd-3-clause", "gpl-3.0", "agpl-3.0", "mpl-2.0"}
PIPELINES = {"automatic-speech-recognition": "asr", "text-to-speech": "tts",
             "translation": "mt", "text-generation": "llm", "fill-mask": "nlp",
             "token-classification": "nlp", "image-to-text": "ocr", "text-classification": "nlp"}
DATA = (".parquet", ".csv", ".jsonl", ".tsv", ".wav", ".flac", ".arrow", ".mp3")
WEIGHTS = (".safetensors", ".gguf", ".onnx", ".h5", ".pt", ".pth")
CODE = (".py", ".js", ".ts", ".rs", ".go", ".java", ".cpp", ".ipynb", ".php", ".dart", ".swift")


class Hold(Exception):
    """A failed mandatory check cannot be offset by extra points."""


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def explicit(text):
    text = re.sub(r"\bpush[\s_-]*to[\s_-]*talk\b", " ", text, flags=re.I)
    return bool(LANGUAGE.search(title_key(re.sub(r"([a-z])([A-Z])", r"\1 \2", text))))


def relevance(row):
    text = row["title"]
    if row.get("source") in ("huggingface", "github", "gitlab"):
        text = text.split("/")[-1]
    if explicit(text):
        return "specific"
    markers = row.get("pashto_evidence", {}).get("markers", [])
    if any(m.lower() in CODES for m in markers) or re.search(r"\b(ps_af|pbt_arab|ps_pk)\b", text, re.I):
        return "inclusive"
    if REGION.search(text) or explicit(row.get("summary", "")):
        return "related"
    return "incidental"


def license_id(value):
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    require(isinstance(value, str) and value.lower() in LICENSES, "license_review")
    return value.lower()


def task_hints(title):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", title)
    tasks = suggested_tasks({"title": text})
    for pattern, task in [(r"\b(stemmer|stemming|tokenization|transliteration|corpus|nlp)\b", "nlp"),
                          (r"\b(bench|benchmark|evaluation)\b", "benchmarking"),
                          (r"\bstt\b|speech to text|د غږ پېژندنه", "asr"),
                          (r"ژباړه|ترجمہ", "translation"), (r"قاموس|لغت", "dictionary")]:
        if re.search(pattern, title_key(text)):
            tasks.append(task)
    return list(dict.fromkeys(tasks))


class Citation(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "meta":
            self.meta.setdefault(fields.get("name"), []).append(fields.get("content", ""))


def paper_title(expected, actual):
    require(title_key(expected) == title_key(actual), "publisher_title_mismatch")


def verify(row, get, facts=None):
    """Return trusted fields only. Endpoint paths are built from constrained identifiers."""
    title, url, category = row["title"], row["url"], row["category"]
    source = row["source"]
    require(3 <= len(title) <= 220 and re.fullmatch(r"[\w .,:;!?+()'’–—/&-]+", title), "unsafe_title")
    tasks = task_hints(title.split("/")[-1] if source in ("github", "huggingface") else title)
    if facts is None:
        facts = {}
    facts.update(tasks=tasks, evidence_url=url, relevance=relevance(row))
    key = canonical_url(url)
    require(re.fullmatch(r"https?://[a-zA-Z0-9./_:%+-]+", url), "unsafe_url")
    zen = re.fullmatch(r"https://doi.org/10\.5281/zenodo\.(\d+)", key)
    doi = re.fullmatch(r"https://doi.org/(10\.\d{4,9}/[a-z0-9._;()/:-]+)", key)
    if source == "kaggle" and category == "dataset":
        match = re.fullmatch(r"https://www.kaggle.com/datasets/([a-z0-9_-]+/[a-z0-9_-]+)", url, re.I)
        require(match, "source_mismatch")
        ref = match[1]
        api = "https://www.kaggle.com/api/v1/datasets/"
        info = json.loads(get(api + "view/" + ref))
        require(info.get("ref") == ref and info.get("isPrivate") is False, "access_or_identity")
        paper_title(title, info["title"])
        require(info.get("totalBytes", 0) > 0, "missing_dataset_files")
        facts.update(publisher=True, access=True, revision=bool(info.get("currentVersionNumber")))
        desc = info.get("description") or ""
        require(explicit(desc) and len(desc) >= 100, "weak_description")
        facts["docs"] = True
        license_names = {"CC BY-SA 4.0":"cc-by-sa-4.0", "CC BY 4.0":"cc-by-4.0",
                         "Attribution 4.0 International (CC BY 4.0)":"cc-by-4.0", "MIT":"mit",
                         "Apache 2.0":"apache-2.0", "CC0: Public Domain":"cc0-1.0"}
        facts["license"] = license_id(license_names.get(info.get("licenseName")))
        files = json.loads(get(api + "list/" + ref))["datasetFiles"]
        require(any(f.get("name","").lower().endswith(DATA + (".arrow", ".txt")) and
                    f.get("totalBytes", 0) > 0 for f in files), "missing_dataset_files")
        facts["evidence"] = "Pashto dataset with documented usage, a publisher license and listed data files on Kaggle."
    elif source == "huggingface" and category in ("dataset", "model"):
        require(re.fullmatch(r"[\w-]+/[\w.-]+", title, re.ASCII) and not title.endswith(("/.", "/..")), "invalid_id")
        path = "datasets/" if category == "dataset" else ""
        require(url == "https://huggingface.co/" + path + title, "source_mismatch")
        card = json.loads(get(f"https://huggingface.co/api/{category}s/{title}"))
        require(card.get("id") == title and card.get("private") is False and card.get("gated") is False,
                "access_or_identity")
        facts.update(publisher=True, access=True)
        files = [f["rfilename"].lower() for f in card.get("siblings", []) if f.get("size", 1)]
        meta = card.get("cardData") or {}
        langs = meta.get("language", [])
        if isinstance(langs, str):
            langs = [langs]
        require(any(str(x).lower() in CODES for x in langs),
                "conflicting_language_tag" if langs else "missing_language_tag")
        if len(langs) > 1 or facts["relevance"] != "specific":
            facts["relevance"] = "inclusive"
        if category == "model" and "tokenizer" in title.lower() and (
                "tokenizer.json" in files or (any(f.endswith(".model") for f in files)
                                              and any(f.endswith(".vocab") for f in files))):
            require("readme.md" in files, "missing_usage_evidence")
            facts.update(category="tool", tasks=["nlp"])
        elif category == "model" and "kenlm" in title.lower() and any(
                f.endswith((".binary", ".arpa")) for f in files):
            require("readme.md" in files, "missing_usage_evidence")
            facts.update(tasks=["nlp"])
        elif category == "model":
            if any(f.endswith(DATA) for f in files) and not any(f.endswith(WEIGHTS + (".bin",)) for f in files):
                raise Hold("dataset_in_model_repository")
            require(any(f.endswith(WEIGHTS) or re.search(r"(?:^|/)(pytorch_model|adapter_model)(-\d+-of-\d+)?\.bin$", f)
                        for f in files), "missing_weights")
            require("config.json" in files or "adapter_config.json" in files or
                    any(f.endswith(".gguf") for f in files), "missing_config")
        else:
            require(any(f.endswith(DATA) for f in files), "missing_dataset_files")
        facts.update(content=True, docs="readme.md" in files, revision=bool(card.get("sha")))
        pipeline = PIPELINES.get(card.get("pipeline_tag"))
        if pipeline and category == "model" and not facts.get("category"):
            facts["tasks"] = [pipeline]
        if category == "dataset" and not tasks:
            tags = meta.get("task_categories", [])
            if isinstance(tags, str):
                tags = [tags]
            facts["tasks"] = sorted({PIPELINES[tag] for tag in tags if tag in PIPELINES})
        facts.update(license=license_id(meta.get("license")), evidence="Pashto language tag and category-specific files verified on Hugging Face.")
    elif source == "github" and category in ("code", "project", "tool"):
        require(re.fullmatch(r"[\w-]+/[\w.-]+", title, re.ASCII) and not title.endswith(("/.", "/.."))
                and url == "https://github.com/" + title, "source_mismatch")
        api = "https://api.github.com/repos/" + title
        repo = json.loads(get(api))
        require(repo.get("full_name") == title and all(repo.get(k) is False for k in
                ("private", "archived", "disabled", "fork")), "repo_unavailable_or_fork")
        facts.update(publisher=True, access=True)
        lic = license_id((repo.get("license") or {}).get("spdx_id"))
        doc = json.loads(get(api + "/readme"))
        readme = base64.b64decode(doc["content"]).decode("utf8", "replace")
        require(explicit(readme) and len(readme.strip()) >= 150 and
                re.search(r"\b(install|usage|example|quickstart|getting started|pip|npm)\b", readme, re.I),
                "missing_usage_evidence")
        facts.update(docs=True, license=lic)
        tree = json.loads(get(api + "/git/trees/HEAD?recursive=1"))
        require(any(f.get("type") == "blob" and f.get("size", 0) >= 200 and
                    f["path"].lower().endswith(CODE) and not f["path"].startswith((".github/", "vendor/", "node_modules/"))
                    for f in tree.get("tree", [])), "missing_implementation")
        facts.update(license=lic, docs=True, revision=bool(tree.get("sha")),
                     evidence="Pashto usage documented in the README with source files and a declared license.")
    elif category == "paper" and re.fullmatch(r"https://arxiv.org/abs/\d{4}\.\d{4,5}", key):
        require(tasks and explicit(title), "insufficient_topic")
        parser = Citation()
        parser.feed(get(key).decode("utf8"))
        meta = parser.meta
        paper_title(title, meta.get("citation_title", [""])[0])
        require(meta.get("citation_author") and meta.get("citation_date"), "missing_citation")
        require(not any("withdrawn" in v.lower() for v in meta.get("description", [])), "withdrawn")
        facts.update(url=key, evidence_url=key, docs=True, revision=True,
                     authors=meta["citation_author"], year=meta["citation_date"][0][:4],
                     evidence="Pashto title, author and date matched the arXiv citation metadata.")
    elif zen and source in ("zenodo", "datacite", "openalex", "crossref"):
        api = "https://zenodo.org/api/records/" + zen[1]
        record = json.loads(get(api))
        meta = record["metadata"]
        require(str(record["id"]) == zen[1] and meta.get("access_right") == "open", "access_or_identity")
        paper_title(title, meta["title"])
        facts.update(publisher=True, access=True)
        description = re.sub("<[^>]+>", " ", meta.get("description", ""))
        require(explicit(description) and len(description) >= 100, "weak_description")
        kind = meta["resource_type"]["type"]
        files = [f["key"].lower() for f in record.get("files", []) if f.get("size", 0) > 0]
        if category == "paper":
            require(kind == "publication" and any(f.endswith(".pdf") for f in files), "missing_paper")
        elif category == "dataset":
            require(kind == "dataset" and any(f.endswith(DATA) for f in files), "missing_dataset_files")
        elif category == "code":
            require(kind == "software" and any(f.endswith(CODE) for f in files), "missing_implementation")
        else:
            raise Hold("category_review")
        facts.update(docs=True, content=True)
        authors = [a["name"] for a in meta["creators"]]
        require(authors and meta.get("publication_date"), "missing_citation")
        facts.update(license=license_id(meta["license"]["id"]), docs=True, revision=True, authors=authors,
                     year=meta["publication_date"][:4], evidence_url="https://zenodo.org/records/" + zen[1],
                     concept=str(record.get("conceptrecid") or ""), evidence="Pashto title and description with matching files on Zenodo.")
    elif doi and category == "paper" and source in ("openalex", "crossref", "datacite", "other"):
        work = json.loads(get("https://api.crossref.org/works/" + quote(doi[1], safe="/")))["message"]
        require(work["DOI"].lower() == doi[1] and work["type"] in ("journal-article", "proceedings-article"),
                "doi_mismatch")
        paper_title(title, work["title"][0])
        require(not work.get("update-to") and not work.get("updated-by"), "publication_update")
        facts.update(publisher=True, access=True)
        require(explicit(work.get("abstract", "")), "abstract_not_confirmed")
        authors = [a.get("family") or a.get("name") for a in work["author"]]
        require(authors and all(authors), "missing_authors")
        facts.update(url=key, evidence_url=key, docs=True, revision=True, authors=authors,
                     year=work["published"]["date-parts"][0][0],
                     evidence="DOI, title and Pashto abstract confirmed in Crossref metadata.")
    else:
        raise Hold("source_review")
    facts.update(publisher=True, access=True, content=True)
    if "year" in facts:
        require(re.fullmatch(r"[0-9]{4}", str(facts["year"])), "invalid_year")
        require(all(isinstance(a,str) and a.strip() for a in facts["authors"]), "invalid_authors")
    require(facts["tasks"], "unclassified_task")
    require(facts["relevance"] in ("specific", "inclusive"), "weak_language_evidence")
    return facts
