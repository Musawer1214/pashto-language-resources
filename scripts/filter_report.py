"""Deterministic evidence scores and non-destructive retrospective catalog checks."""
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from scripts.catalog_identity import canonical_url, title_key, citation_key
from scripts.source_checks import relevance
from scripts.resource_quality import resource_quality_flags


def score(row, facts):
    paper = row["category"] == "paper"
    points = {
        "language": {"specific": 25, "inclusive": 22, "related": 8, "incidental": 0}[facts["relevance"]],
        "publisher": 10 if facts.get("publisher") else 0,
        "access": 10 if facts.get("access") else 0,
        "content": 15 if facts.get("content") else 0,
        "documentation": 10 if facts.get("docs") else 0,
        "terms_or_citation": 10 if (facts.get("authors") and facts.get("year") if paper else facts.get("license")) else 0,
        "task": 10 if facts.get("tasks") else 0,
        "metadata": 5 if facts.get("evidence") and row.get("source") else 0,
        "revision": 5 if facts.get("revision") else 0,
    }
    return points


class Index:
    def __init__(self, rows):
        self.urls, self.ids, self.titles, self.citations, self.concepts = {}, {}, {}, {}, {}
        for row in rows:
            self.add(row)

    def add(self, row, facts=None):
        meta = {**row, **(facts or {})}
        rid = row["id"]
        self.ids[rid] = self.urls[canonical_url(row["url"])] = rid
        self.titles[title_key(row["title"])] = rid
        if citation_key(meta):
            self.citations[citation_key(meta)] = rid
        if meta.get("concept"):
            self.concepts[meta["concept"]] = rid

    def match(self, row, facts=None):
        key = canonical_url((facts or {}).get("url", row["url"]))
        if key in self.urls:
            return "duplicate_url", self.urls[key]
        if row["id"] in self.ids:
            return "duplicate_id", row["id"]
        meta = {**row, **(facts or {})}
        if meta.get("concept") in self.concepts:
            return "related_version", self.concepts[meta["concept"]]
        if citation_key(meta) in self.citations:
            return "matching_citation", self.citations[citation_key(meta)]
        title = title_key(row["title"])
        if title in self.titles:
            return "matching_title", self.titles[title]
        if len(title) >= 32:
            for other, rid in self.titles.items():
                if abs(len(title) - len(other)) <= 6 and SequenceMatcher(None, title, other).ratio() >= .95:
                    return "similar_title", rid
        return None


def historical(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[title_key(row["title"])].append(row["id"])
    items = []
    for row in rows:
        flags = list(resource_quality_flags(row))
        if not row.get("license") and row["category"] != "paper":
            flags.append("missing_license")
        if len(groups[title_key(row["title"])]) > 1:
            flags.append("matching_title")
        signal = relevance(row)
        if signal in ("related", "incidental"):
            flags.append("check_language")
        items.append(dict(id=row["id"], relevance=signal, flags=flags))
    return {"count": len(items), "flags": dict(Counter(f for item in items for f in item["flags"])),
            "items": items, "title_groups": [v for v in groups.values() if len(v) > 1]}


def report(feed, decisions, resources):
    return dict(feed_date=feed["generated_on"][:10], candidates=len(decisions),
                decisions=dict(Counter(d["decision"] for d in decisions)),
                reasons=dict(Counter(d["reason"] for d in decisions)),
                sources=dict(Counter(d["source"] for d in decisions)),
                prior_removals=len(feed.get("skipped_prior_removals", [])),
                fallbacks=[note for note in feed.get("warnings", []) if " → " in note],
                errors=[e.split(":")[0] for e in feed.get("errors", [])],
                catalog=historical(resources), records=decisions)
