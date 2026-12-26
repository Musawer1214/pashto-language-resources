import json
from urllib.error import HTTPError

import pytest

from scripts import sync_resources as sync
from scripts.daily_catalog import update
from scripts.filter_report import report


def test_semantic_bulk_one_request_and_doi(monkeypatch):
    calls = []
    def search(url, **kwargs):
        calls.append(url)
        return {"data":[{"title":"Pashto NLP", "externalIds":{"DOI":"10.1234/paper"}},
                        {"title":"English OCR", "url":"https://example.org"}]}
    monkeypatch.setattr(sync, "_fetch_json", search)
    result = sync.fetch_semantic_scholar(20)
    assert len(calls) == 1 and "/search/bulk?" in calls[0]
    assert [r["url"] for r in result] == ["https://doi.org/10.1234/paper"]


def unavailable():
    raise HTTPError("https://example.org",403,"Forbidden",{},None)


def test_harvard_fallback_scoped_and_disclosed(monkeypatch):
    def search(url, **kwargs):
        assert "prefix=10.7910" in url
        attrs = {"types":{"resourceTypeGeneral":"Dataset"}, "titles":[{"title":"Pashto speech"}]}
        return {"data":[{"id":"10.7910/DVN/XY123", "attributes":attrs},
                        {"id":"10.0000/elsewhere", "attributes":attrs}]}
    monkeypatch.setattr(sync,"_fetch_json",search)
    notes = []
    rows = sync.discover("dataverse",unavailable,20,notes)
    assert len(rows)==1 and rows[0]["source"] == "dataverse"
    assert "403" in notes[0]
    assert report({"generated_on":"2026-12-26","warnings":notes},[],[])["fallbacks"] == notes


def test_rate_limit_fallback_keeps_true_source(monkeypatch):
    monkeypatch.setattr(sync,"fetch_crossref_papers",lambda n:[{"source":"crossref"}])
    notes = []
    rows = sync.discover("semantic-scholar",unavailable,20,notes)
    assert rows == [{"source":"crossref"}] and "Crossref" in notes[0]
    monkeypatch.setattr(sync,"fetch_crossref_papers",lambda n:unavailable())
    with pytest.raises(RuntimeError,match="Crossref"):
        sync.discover("semantic-scholar",unavailable,20,[])


def decision(title, source, category, url, get):
    row = dict(title=title, id="candidate-sample", source=source, category=category,
               status="candidate", url=url)
    log = []
    new = update({"resources":[]},{"candidates":[row]},(),lambda u:json.dumps(get(u)).encode(),log)
    return new, log[0]["reason"]


@pytest.mark.parametrize("title,files,category", [
    ("org/pashto-kenlm", ["model.binary"], "model"),
    ("org/pashto-tokenizer", ["bpe.model","bpe.vocab"], "tool")
])
def test_non_neural_artifacts(title,files,category):
    card = dict(id=title, private=False, gated=False, cardData={"language":"ps","license":"mit"},
                siblings=[{"rfilename":f} for f in files+["README.md"]])
    def check():
        return decision(title,"huggingface","model","https://huggingface.co/"+title,lambda _:card)
    assert check()[0][0]["category"] == category
    card["cardData"]["language"] = ["en"]
    assert check()[1] == "conflicting_language_tag"
    card["cardData"].pop("language")
    assert check()[1] == "missing_language_tag"


def test_kaggle_verifies_identity_license_and_real_files():
    title="Roman Pashto Transliteration Pairs"
    info=dict(ref="org/pairs",title=title,isPrivate=False,totalBytes=1200,licenseName="CC BY 4.0",
              description="Pashto data for transliteration. " * 6)
    files=[dict(name="pairs.csv",totalBytes=1200)]
    def check():
        return decision(title,"kaggle","dataset","https://www.kaggle.com/datasets/org/pairs",
                        lambda u:info if "/view/" in u else {"datasetFiles":files})
    assert check()[0][0]["license"] == "cc-by-4.0"
    files.clear()
    assert check()[1] == "missing_dataset_files"
    info["licenseName"]="Unknown"
    assert check()[1]=="license_review"
    info["isPrivate"]=True
    assert check()[1]=="access_or_identity"
