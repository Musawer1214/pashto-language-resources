import base64
import json
from urllib.error import HTTPError

import pytest

from scripts import sync_resources as sync
from scripts.catalog_identity import canonical_url
from scripts.daily_catalog import update
from scripts.filter_report import Index, historical
from scripts.source_checks import relevance


def item(title, url, category="paper", source="arxiv", rid="candidate-one"):
    return dict(id=rid, title=title, url=url, category=category, source=source, status="candidate")


def check(row, response):
    decisions = []
    def get(url):
        data = response(url) if callable(response) else response
        return data if isinstance(data, bytes) else json.dumps(data).encode()
    new = update({"resources": []}, {"candidates": [row]}, (), get, decisions)
    assert 0 <= decisions[0]["score"] <= 100
    assert decisions[0]["score"] == sum(decisions[0]["points"].values())
    return new, decisions[0]


def test_arxiv_requires_exact_structured_title():
    row = item("Pashto speech recognition", "http://arxiv.org/abs/2612.12345v1")
    assert check(row, b"<title>Other</title><p>Pashto speech recognition</p>")[1]["reason"] == "publisher_title_mismatch"
    assert not check(row, b'<meta name="citation_title" content="Pashto speech recognition">')[0]


def test_multilingual_category_checks_and_tasks():
    row = item("team/multilingual", "https://huggingface.co/team/multilingual", "model", "huggingface")
    card = dict(id=row["title"], private=False, gated=False, pipeline_tag="automatic-speech-recognition",
                cardData={"license": ["mit"], "language": ["en","pbu"], "task_categories":["automatic-speech-recognition"]})
    def run(*files):
        return check(row, dict(card, siblings=[{"rfilename": f} for f in files]))
    assert run("sample.csv", "config.json")[1]["reason"] == "dataset_in_model_repository"
    assert run("model.safetensors")[1]["reason"] == "missing_config"
    new, record = run("model.safetensors", "config.json", "README.md")
    assert record["relevance"] == "inclusive"
    assert new[0]["tasks"] == ["asr"] and new[0]["license"] == "mit"
    row.update(category="dataset", url="https://huggingface.co/datasets/team/multilingual")
    assert not run("model.safetensors", "config.json")[0]
    assert run("train.parquet", "README.md")[0]
    card["cardData"]["license"] = ["mit","other"]
    assert not run("train.parquet")[0]


def test_github_requires_documentation_license_and_code():
    row = item("team/PashtoBench", "https://github.com/team/PashtoBench", "code", "github")
    repo = dict(full_name=row["title"], private=False, archived=False, disabled=False, fork=False,
                license={"spdx_id":"MIT"})
    def get(url):
        if url.endswith("readme"):
            return {"content":base64.b64encode(b"Pashto usage example " * 10).decode()}
        if "/trees/" in url:
            return {"sha":"v1","tree":[dict(type="blob", size=320, path="evaluate.py")]}
        return repo
    assert check(row, get)[0][0]["tasks"] == ["benchmarking"]
    repo["fork"] = True
    assert not check(row, get)[0]


def test_publication_evidence_and_withdrawal():
    row = item("Pashto OCR", "https://doi.org/10.1234/example", source="openalex")
    work = dict(DOI="10.1234/example", title=["Pashto OCR"], type="journal-article",
                abstract="Pashto OCR results", author=[{"family":"Example"}], published={"date-parts":[[2021]]})
    assert check(row, {"message":work})[0][0]["year"] == "2021"
    work["updated-by"] = ["notice"]
    assert not check(row, {"message":work})[0]


def test_zenodo_files_and_identity():
    row = item("Pashto speech corpus", "https://zenodo.org/records/123", "dataset","zenodo")
    meta = dict(title=row["title"], description="Pashto speech recordings " * 8, access_right="open",
                resource_type={"type":"dataset"}, license={"id":"cc-by-4.0"},
                creators=[{"name":"Example"}], publication_date="2025-01-01")
    record = dict(id=123, metadata=meta, conceptrecid="12", files=[{"size":1423,"key":"train.wav"}])
    new, _ = check(row, record)
    assert new[0]["concept"] == "12"
    record["files"] = []
    assert not check(row, record)[0]


def test_identity_and_historical_review():
    for a,b in [
        ("http://dx.doi.org/10.5281/ZENODO.123", "https://zenodo.org/records/123"),
        ("https://doi.org/10.48550/arXiv.2505.10055", "https://arxiv.org/pdf/2505.10055v2.pdf"),
        ("https://github.com/User/Repo.git", "https://github.com/user/repo/"),
    ]:
        assert canonical_url(a) == canonical_url(b)
    row = item("Orakzai grammar", "https://example.org")
    assert relevance(row) == "related"
    assert historical([row])["flags"]["check_language"] == 1
    index = Index([dict(row, concept="12",authors=["A"],year="2025")])
    other = dict(row, url="https://example.com", id="candidate-b")
    assert index.match(other, {"concept":"12"})[0] == "related_version"
    assert index.match(other, {"authors":["A"],"year":"2025"})[0] == "matching_citation"


@pytest.mark.parametrize("function,status", [(sync.fetch_semantic_scholar,429),(sync.fetch_dataverse_datasets,403)])
def test_stop_blocked_queries(monkeypatch, function, status):
    attempts = []
    def fail(url, **kwargs):
        attempts.append(url)
        raise HTTPError(url,status,"unavailable",{},None)
    monkeypatch.setattr(sync,"_fetch_json",fail)
    with pytest.raises((HTTPError, RuntimeError)):
        function(3)
    assert len(attempts) == 1


def test_discovery_skips_indexed_before_limit(monkeypatch):
    def fake(*args, **kwargs):
        return [{"id":"org/Pashto-old"},{"id":"org/Pashto-new"}]
    monkeypatch.setattr(sync, "_fetch_json", fake)
    rows = sync.fetch_huggingface("models", 1, {"https://huggingface.co/org/pashto-old"})
    assert rows[0]["title"] == "org/Pashto-new"


def test_report_totals_and_catalog_consistency():
    from pathlib import Path
    report = json.loads(Path("docs/health.json").read_text(encoding="utf8"))
    assert len(report["records"]) == report["candidates"] == sum(report["decisions"].values())
    assert report["catalog"]["count"] == len(report["catalog"]["items"])
    assert report["decisions"].get("publish", 0) == sum(
        row["decision"] == "publish" for row in report["records"]
    )
    for record in report["records"]:
        assert record["score"] == sum(record["points"].values())
        if record["decision"] == "publish":
            assert record["score"] >= 80 and record["reason"] == "checks_passed"
