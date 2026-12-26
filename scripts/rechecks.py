"""Persist minimal public candidate identities between scheduled runs.

No prior score, license or approval is reused. All due rows pass through the
same publisher checks and publication limits as new discoveries.
"""
from datetime import date, timedelta

from scripts.catalog_identity import canonical_url
from scripts.sync_resources import _load_prior_hard_removals


def prepare(feed, previous, catalog, excluded, removal_log):
    today = date.fromisoformat(feed["generated_on"][:10])
    ids, urls, _ = _load_prior_hard_removals(removal_log)
    ids.update(r["id"] for r in catalog["resources"] + excluded if "id" in r)
    urls.update(canonical_url(r["url"]) for r in catalog["resources"] + excluded)
    pending = {}
    for item in previous.get("rechecks", []):
        key = canonical_url(item["url"])
        if item["id"] not in ids and key not in urls:
            pending[key] = item
    selected = {}
    for row in feed["candidates"]:
        key = canonical_url(row["url"])
        if key in pending and pending[key]["next"] > today.isoformat():
            # Keep the latest description, but do not hammer the same endpoint.
            pending[key] = dict(pending[key], title=row["title"])
            continue
        selected[key] = row
    extra = 0
    for key, item in sorted(pending.items(), key=lambda pair: pair[1]["next"]):
        if extra >= 20 or item["next"] > today.isoformat():
            break
        if key not in selected:
            selected[key] = {**item, "status":"candidate"}
            extra += 1
    return {**feed, "candidates": list(selected.values()), "candidate_count":len(selected)}, pending


def schedule(feed, pending, decisions):
    today = date.fromisoformat(feed["generated_on"][:10])
    for row, entry in zip(feed["candidates"], decisions, strict=True):
        key = canonical_url(row["url"])
        last = pending.pop(key, {})
        if entry["decision"] in ("exclude", "publish"):
            continue
        attempt = last.get("attempt", 0) + 1
        # Publisher outages retry quickly. Sparse metadata backs off to monthly.
        delay = {"retry":min(7, 2 ** min(3, attempt - 1)), "defer":1}.get(
            entry["decision"], (7, 14, 30)[min(2, attempt - 1)])
        due = (today + timedelta(days=delay)).isoformat()
        entry["next_check"] = due
        identity = {k:row[k] for k in ("id", "url", "category", "source", "title")}
        pending[key] = dict(identity, attempt=attempt, next=due)
    return sorted(pending.values(), key=lambda r:(r["next"], r["id"]))
