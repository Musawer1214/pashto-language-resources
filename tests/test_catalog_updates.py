import io
import json
from pathlib import Path

import pytest

from scripts import sync_resources as sync
from scripts.catalog_descriptions import describe
from scripts.catalog_identity import canonical_url
from scripts.daily_catalog import history
from scripts.enrich_catalog import publisher_fields
from scripts.filter_report import Index
from scripts.source_checks import explicit


def test_history_replay_and_corrections():
    old = {"feed_date": "2026-12-27", "catalog": {"count": 365}, "history": {"2026-12-27": 368}}
    run = {"feed_date": "2026-12-28", "catalog": {"count": 365}}
    assert history(old, run) == {"2026-12-27": 368, "2026-12-28": 365}
    assert history(run, run) == {"2026-12-28": 365}
    assert history(old, dict(run, simulation=True)) == old["history"]


def test_repository_aliases():
    url = "https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi%3A10.7910%2FDVN%2FXYZ"
    doi = "https://doi.org/10.7910/dvn/xyz"
    assert canonical_url(url) == doi
    assert canonical_url("https://huggingface.co/datasets/org/x/tree/main?ref=home") == "https://huggingface.co/datasets/org/x"
    index = Index([dict(id="old", url=doi, title="First")])
    row = dict(id="new", title="Different", url="https://example.org/x")
    assert index.match(row, {"url": url}) == ("duplicate_url", "old")


@pytest.mark.parametrize("phrase", ["Pushto-Talk", "Push to Talk", "PUSH_TO_TALK"])
def test_telecom_false_positive(phrase):
    assert not explicit(phrase)
    assert not sync._contains_pashto_marker(phrase)
    assert explicit("Pashto " + phrase)


def test_no_promoting_hints():
    row = dict(category="paper", url="https://example.org", title="Pashto dialects", tasks=[],
               primary_use="Automated discovery entry for Pashto resource tracking.",
               summary="Candidate paper returned from search")
    describe(row)
    assert "linguistics" in row["summary"] and not row["tasks"]
    assert describe(row.copy()) == row


def test_enrichment_checks_identity_and_existing_fields():
    row = {"url": "https://huggingface.co/org/x"}
    data = dict(id="org/x", cardData={"license": "MIT"}, pipeline_tag="text-generation")
    def get(url):
        return json.dumps(data).encode()
    assert publisher_fields(row, get) == dict(tasks=["llm"], license="mit", license_url=row["url"])
    assert not publisher_fields(dict(row, license="custom", tasks=["test"]), get)
    data["cardData"]["license"] = ["mit", "other"]
    assert publisher_fields(row, get) == {"tasks": ["llm"]}
    data["id"] = "wrong/x"
    assert not publisher_fields(row, get)


@pytest.mark.parametrize("source,domain,key,header", [
    ("semantic-scholar", "api.semanticscholar.org", "S2_API_KEY", "X-api-key"),
    ("dataverse", "dataverse.harvard.edu", "DATAVERSE_API_TOKEN", "X-dataverse-key"),
])
def test_scoped_credentials(monkeypatch, source, domain, key, header):
    monkeypatch.setenv(key, "test")
    requests = []
    def get(req, **kwargs):
        requests.append(req)
        return io.BytesIO(b"{}")
    monkeypatch.setattr(sync.urllib.request, "urlopen", get)
    for suffix in ["/test", ".example.org/test"]:
        sync._fetch_bytes("https://" + domain + suffix, source_name=source)
    assert requests[0].unredirected_hdrs[header] == "test"
    assert header not in requests[0].headers
    assert not requests[1].has_header(header)


def test_schedule_safety():
    workflow = Path(".github/workflows/resource_sync.yml").read_text(encoding="utf8").split("\n  sync:")[0]
    assert "17 4,12 * * *" in workflow and '"$last" == "$today"' in workflow
    assert "git push origin HEAD:refs/heads/main" in workflow
    assert "gh pr merge" not in workflow and "--force" not in workflow
    assert workflow.index("git diff --exit-code") < workflow.index("git push origin")


def test_publication_gate():
    from scripts.check_publication import check
    old = {"resources": [{"id": "original"}]}
    added = [{"id": str(i)} for i in range(100)]
    new = {"resources": old["resources"] + added}
    report = dict(simulation=False, feed_date="today", history={"today": 101}, catalog={"count": 101},
                  records=[dict(r, decision="publish", score=80, reason="checks_passed") for r in added])
    check(old, new, report)
    for invalid in (dict(report, simulation=True), dict(report, history={"today": 0}),
                    dict(report, records=report["records"][:-1])):
        with pytest.raises(ValueError):
            check(old, new, invalid)
    with pytest.raises(ValueError):
        check(old, {"resources": [{"id": "replaced"}] + added}, report)
    report["records"][0]["score"] = 79
    with pytest.raises(ValueError):
        check(old, new, report)
