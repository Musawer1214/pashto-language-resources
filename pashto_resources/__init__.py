"""Read the public Pashto catalog or a local checkout using the standard library."""

import json
from pathlib import Path
from urllib.request import urlopen

BASE = "https://musawer1214.github.io/pashto-language-resources/"


def search(*, category=None, task=None, license_id=None, query="", docs=None):
    """Return matching records. Task filtering excludes unconfirmed title hints.

    Pass docs=Path("docs") to work offline from a checkout.
    """
    paths = ["search/resources.json", "papers/resources.json"]
    if category:
        paths = [paths[1] if category == "paper" else paths[0]]
    matches = []
    for path in paths:
        if docs is None:
            with urlopen(BASE + path, timeout=20) as response:
                payload = json.load(response)
        else:
            payload = json.loads((Path(docs) / path).read_text(encoding="utf-8"))
        for row in payload["resources"]:
            if category and row["category"] != category:
                continue
            if task and task not in row["tasks"]:
                continue
            if license_id and license_id != row.get("license"):
                continue
            if query.casefold() in (row["title"] + " " + row["summary"]).casefold():
                matches.append(row)
    return matches
