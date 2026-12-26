import json
from scripts.daily_catalog import update


def paper(i=1):
    return dict(id=f"candidate-arxiv-{i}", title=f"Pashto speech recognition {i}",
                category="paper", source="arxiv", status="candidate",
                url=f"http://arxiv.org/abs/2612.1234{i}v1")


def test_all_eligible_records_publish_together_and_replay_is_empty():
    old = {"id": "existing", "title": "Other", "url": "https://example.com/"}
    catalog = {"resources": [old.copy()]}
    feed = {"candidates": [paper(i) for i in range(7)]}
    def get(url):
        title = paper(int(url[-1]))["title"]
        return (f'<meta name="citation_title" content="{title}">'
                '<meta name="citation_author" content="Researcher">'
                '<meta name="citation_date" content="2026/01/01">').encode()
    decisions = []
    added = update(catalog, feed, (), get, decisions)
    assert len(added) == len(decisions) == 7
    assert all(r["decision"] == "publish" for r in decisions)
    assert catalog["resources"][0] == old
    assert update(catalog, feed, (), get) == []


def test_reject_uncertain_sources():
    invalid = [dict(paper(), url="https://example.org/abs/2612.12341"),
               dict(paper(), title="History of Pashto"),
               dict(paper(), title="English speech recognition"),
               dict(paper(), title="Pashto OCR <tag>")]
    assert not update({"resources": []}, {"candidates": invalid}, (), lambda _: 1/0)
    feed = {"candidates": [paper()]}
    assert not update({"resources": []}, feed, (), lambda _: b"error")
    assert not update({"resources": []}, feed, (paper()["url"],), lambda _: paper()["title"].encode())


def test_card_requirements():
    name = "group/Pashto-ASR"
    feed = {"candidates": [dict(paper(), title=name, category="model", source="huggingface",
                                url="https://huggingface.co/" + name)]}
    card = dict(id=name, private=False, gated=False, siblings=[{"rfilename":"model.safetensors"}, {"rfilename":"config.json"}],
                cardData={"language":["ps"],"license":"mit"}, pipeline_tag="automatic-speech-recognition")
    def run(**changes):
        return update({"resources":[]}, feed, (), lambda _: json.dumps(dict(card, **changes)).encode())
    assert run()[0]["license"] == "mit"
    assert not run(gated=True)
    assert not run(siblings=[])
    assert not run(cardData={"language":"en", "license":"mit"})
