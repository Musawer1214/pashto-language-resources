"""Score paired UTF-8 JSONL transcripts without downloading models or audio."""

import argparse
import json
import unicodedata
from pathlib import Path


def distance(a, b):
    """Levenshtein edit distance with linear auxiliary space."""
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        row = [i]
        for j, right in enumerate(b, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (left != right)))
        previous = row
    return previous[-1]


def normalize(text):
    text = unicodedata.normalize("NFC", text).replace("ـ", "")
    return " ".join("".join(
        " " if unicodedata.category(c).startswith("P") else c for c in text
    ).split())


def score(lines):
    totals = {key: [0, 0] for key in ("wer", "cer", "normalized_wer", "normalized_cer")}
    seen = set()
    for number, line in enumerate(lines, 1):
        row = json.loads(line)
        if not isinstance(row, dict) or not all(
            isinstance(row.get(field), str) for field in ("id", "reference", "prediction")
        ):
            raise ValueError(f"Invalid transcript on line {number}")
        uid = row["id"].strip()
        if not uid or uid in seen or not normalize(row["reference"]):
            raise ValueError(f"Missing or repeated ID or empty reference on line {number}")
        seen.add(uid)
        for prefix in ("", "normalized_"):
            ref, hyp = row["reference"], row["prediction"]
            if prefix:
                ref, hyp = normalize(ref), normalize(hyp)
            for metric, a, b in (("wer", ref.split(), hyp.split()), ("cer", ref, hyp)):
                counts = totals[prefix + metric]
                counts[0] += distance(a, b)
                counts[1] += len(a)
    if not seen:
        raise ValueError("No transcripts")
    return {"utterances": len(seen), "metrics": {k: e / n for k, (e, n) in totals.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcripts", type=Path)
    with parser.parse_args().transcripts.open(encoding="utf-8-sig") as stream:
        print(json.dumps(score(stream), indent=2))
