import json
from pathlib import Path

from pashto_resources import search
from scripts.promote_candidates import promote_candidates


def test_catalog_client(tmp_path):
    folder = tmp_path / "search"
    folder.mkdir()
    row = dict(category="dataset", title="Pashto", summary="Example",
               tasks=["nlp"], suggested_tasks=["asr"], license="mit")
    (folder / "resources.json").write_text(json.dumps({"resources": [row]}))
    assert search(docs=tmp_path, category="dataset", task="nlp", query="PASHTO", license_id="mit") == [row]
    assert not search(docs=tmp_path, category="dataset", task="asr")


def test_published_results():
    studies = json.loads(Path("docs/comparisons.json").read_text())
    for study in studies.values():
        assert study["provenance"] == "literature"
        assert study["units"] == "percent"
        assert study["url"].startswith("https://arxiv.org/")
        assert len({r["model"] for r in study["results"]}) == len(study["results"])
        assert all(r["wer"] >= 0 and r["cer"] >= 0 for r in study["results"])


def test_exclusion_blocks_alternate_arxiv_versions():
    row = {"id": "example", "url": "http://arxiv.org/abs/2505.10055v2"}
    promoted, stats = promote_candidates({"resources": []}, {"candidates": [row]},
                                        excluded_urls=("https://arxiv.org/abs/2505.10055",))
    assert not promoted
    assert stats["duplicate"] == 1
