import json
from datetime import date
from urllib.error import HTTPError

import pytest

from scripts.publisher_metadata import CATALOG, OUTPUT, dataset_info, endpoint, parse, refresh, stamp

ROW = dict(id="sample", title="Pashto test", category="dataset", url="https://huggingface.co/datasets/org/test")


@pytest.mark.parametrize("value,expected", [
    ([2020], "2020"), ([2021, 4], "2021-04"), ("2024/02/29", "2024-02-29"),
    ("2023-02-29", None), ("2026-05-12T12:03:00Z", "2026-05-12"), (None, None)
])
def test_precision(value, expected):
    assert stamp(value) == expected


def test_hf_splits_and_identity():
    info = {"splits": [{"name": "train", "num_examples": 10}, {"name": "test", "num_examples": 2}]}
    card = {"id": "org/test", "createdAt": "2025-10-11", "cardData": {"dataset_info": info}}
    assert parse(ROW, "hf", card)["rows"] == 12
    assert not parse(ROW, "hf", dict(card, id="different"))
    assert not parse(ROW, "hf", dict(card, private=True))
    assert not dataset_info([info, info])
    info["splits"].append({"name": "test", "num_examples": 2})
    assert not dataset_info(info)
    assert not dataset_info({"splits": [{"name": "train", "num_examples": -2}]})


def test_refresh_does_not_discard_prior_data_on_failure():
    calls = []
    def get(url):
        calls.append(url)
        if len(calls) > 1:
            raise HTTPError(url, 429, "limit", {}, None)
        return json.dumps(dict(id="org/test", createdAt="2020-04-03")).encode()
    data = refresh([ROW], {}, date(2026, 1, 1), get)
    refresh([ROW], data, date(2026, 1, 3), get)
    assert len(calls) == 1
    refresh([ROW], data, date(2026, 2, 3), get)
    assert len(calls) == 2 and data["sample"]["checked"] == "2026-01-01"
    assert data["sample"]["facts"]["created"] == "2020-04-03"
    other = dict(ROW, url="https://other.org/test")
    assert endpoint(other) is None
    refresh([other], data, date(2026, 2, 4), get)
    assert "facts" not in data["sample"]


def test_metadata_is_associated_with_its_own_resource():
    entries = json.loads(OUTPUT.read_text(encoding="utf8"))
    rows = json.loads(CATALOG.read_text(encoding="utf8"))["resources"]
    for row in rows:
        entry = entries.get(row["id"])
        if not entry:
            continue
        assert stamp(entry["added"])
        assert entry["url"] == row["url"]
        facts = entry.get("facts", {})
        for key in ["published", "created", "updated"]:
            if key in facts:
                assert stamp(facts[key]) == facts[key]
        if "rows" in facts:
            assert facts["rows"] == sum(facts["splits"].values())
