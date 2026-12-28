"""Rank candidates, apply non-negotiable publisher checks and append all qualifying records."""
import argparse
import json
import re
from functools import lru_cache
from http.client import HTTPException
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.catalog_descriptions import describe
from scripts.catalog_identity import canonical_url
from scripts.filter_report import Index, report, score
from scripts.promote_candidates import promote_candidates
from scripts.rechecks import prepare, schedule
from scripts.source_checks import Hold, relevance, task_hints, verify

ROOT = Path("resources/catalog")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@lru_cache(maxsize=32)
def fetch(url):
    request = Request(url, headers={"User-Agent": "Pashto-Resources/2.0"})
    with build_opener(NoRedirect).open(request, timeout=10) as response:
        if response.status != 200:
            raise Hold("publisher_unavailable")
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise Hold("response_too_large")
        return data


def candidate(row, facts):
    extra = {k: facts[k] for k in ("concept", "authors") if facts.get(k)}
    if facts.get("year"):
        extra["year"] = str(facts["year"])
    if facts.get("license"):
        extra.update(license=facts["license"], license_url=facts["evidence_url"], access_type="open")
    category = facts.get("category", row["category"])
    record = dict(id=row["id"], title=row["title"], url=facts.get("url", row["url"]),
                category=category, source=row["source"], status="candidate",
                summary=facts["evidence"], primary_use="Explore Pashto " + ", ".join(facts["tasks"]),
                tasks=facts["tasks"], tags=["pashto", category, "candidate"],
                pashto_evidence=dict(evidence_text=facts["evidence"], evidence_url=facts["evidence_url"],
                                     markers=["pashto"]), **extra)
    return describe(record)


def update(catalog, feed, exclusions, get=fetch, decisions=None):
    log = [] if decisions is None else decisions
    index = Index(catalog["resources"])
    blocked = {canonical_url(url) for url in exclusions}
    ranked, added = [], []
    for row in feed["candidates"]:
        facts = {"relevance": relevance(row), "tasks": task_hints(row["title"])}
        entry = dict(id=row["id"], source=row["source"], url=row["url"], title=row["title"])
        log.append(entry)
        try:
            if not re.fullmatch(r"candidate-[a-z0-9._-]+", row["id"]) or row.get("status") != "candidate":
                raise Hold("invalid_input")
            if canonical_url(row["url"]) in blocked:
                raise Hold("prior_exclusion")
            match = index.match(row)
            if match:
                entry["related_id"] = match[1]
                raise Hold(match[0])
            if facts["relevance"] in ("related", "incidental") and row["source"] != "huggingface":
                raise Hold("weak_language_evidence")
            verify(row, get, facts)
            entry["metadata"] = {k: facts[k] for k in ("authors", "year", "license", "tasks", "concept") if k in facts}
            entry["reason"] = "eligible"
        except Hold as exc:
            entry["reason"] = str(exc)
        except (OSError, HTTPException, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            entry["failure"] = type(exc).__name__
            if getattr(exc, "code", None):
                entry["http_status"] = exc.code
            entry["reason"] = "publisher_unavailable_or_invalid"
        entry["relevance"] = facts["relevance"]
        entry["points"] = score(row, facts)
        entry["score"] = sum(entry["points"].values())
        reason = entry["reason"]
        if reason in ("prior_exclusion", "duplicate_id", "duplicate_url", "invalid_input", "unsafe_title", "unsafe_url"):
            entry["decision"] = "exclude"
        elif reason == "publisher_unavailable_or_invalid":
            entry["decision"] = "retry"
        elif reason in ("matching_title", "similar_title", "weak_language_evidence", "source_review"):
            entry["decision"] = "hold"
        elif reason != "eligible":
            entry["decision"] = "enrich" if entry["score"] >= 60 else "hold"
        elif entry["score"] < 80:
            entry.update(decision="enrich" if entry["score"] >= 60 else "hold", reason="below_threshold")
        else:
            ranked.append((entry, row, facts))
    for entry, row, facts in sorted(ranked, key=lambda triple: (-triple[0]["score"], triple[0]["id"])):
        match = index.match(row, facts)
        if match:
            entry.update(decision="hold", reason=match[0], related_id=match[1])
        else:
            new, _ = promote_candidates(catalog, {"candidates": [candidate(row, facts)]}, excluded_urls=exclusions)
            if new:
                index.add(new[0], facts)
                added.extend(new)
                entry.update(decision="publish", reason="checks_passed")
            else:
                entry.update(decision="hold", reason="catalog_validation")
    return added


def history(prior, current):
    snapshots = dict(prior.get("history", {}))
    for report in (prior, current):
        if report.get("catalog") and not report.get("simulation"):
            if report is current or report["feed_date"] not in snapshots:
                snapshots[report["feed_date"]] = report["catalog"]["count"]
    return dict(sorted(snapshots.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", default="daily-feed.json")
    parser.add_argument("--scheduled", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report", default="docs/health.json")
    args = parser.parse_args()
    path = ROOT / "resources.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    original = list(catalog["resources"])
    if (args.dry_run or not args.scheduled) and Path(args.report).resolve() == Path("docs/health.json").resolve():
        parser.error("Use --report replay.json to keep scheduled rechecks intact")
    pending = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    blocked = json.loads((ROOT / "exclusions.json").read_text(encoding="utf-8"))
    state = {}
    if args.scheduled:
        report_path = Path(args.report)
        prior = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
        pending, state = prepare(pending, prior, catalog, blocked, ROOT / "removal_log.json")
    decisions = []
    additions = update(catalog, pending, tuple(r["url"] for r in blocked), decisions=decisions)
    if additions and not args.dry_run:
        path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    queue = schedule(pending, state, decisions) if args.scheduled else []
    result = report(pending, decisions, original if args.dry_run else catalog["resources"])
    if args.scheduled:
        result["rechecks"] = queue
        if not args.dry_run:
            result["history"] = history(prior, result)
    result["simulation"] = args.dry_run
    Path(args.report).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(result["decisions"], result["reasons"])
