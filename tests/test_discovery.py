import json

import pytest

from scripts.generate_resource_views import suggested_tasks
from scripts.promote_candidates import _canonical_url, _prepare_candidate
from scripts.score_asr import score


def test_hints_are_separate():
    row = {"title": "AbdulMoizShah01/Whisper-Pashto", "tasks": []}
    assert suggested_tasks(row) == ["asr"]
    assert not row["tasks"]
    assert not suggested_tasks(dict(row, tasks=["demo"]))
    assert not suggested_tasks({"title": "whispering"})


def test_arxiv_identity():
    url = "https://arxiv.org/abs/2505.10055"
    assert _canonical_url("http://arxiv.org/pdf/2505.10055v2.pdf") == url
    assert _canonical_url(url + "v3") == url
    assert _canonical_url(url + "0") != url
    assert "review" not in _prepare_candidate({"review": {"stage": "reviewed"}})


def test_transcripts():
    example = json.dumps(dict(id="a", reference="سلام، نړۍ", prediction="سلام نړۍ"))
    empty = json.dumps(dict(id="b", reference="پښتو", prediction=""))
    result = score([example, empty])["metrics"]
    assert result["wer"] == pytest.approx(2 / 3)
    assert result["normalized_wer"] == pytest.approx(1 / 3)
    assert score([example])["metrics"]["normalized_cer"] == 0
    for invalid in ([], [example, example], ["{}"]):
        with pytest.raises(ValueError):
            score(invalid)
