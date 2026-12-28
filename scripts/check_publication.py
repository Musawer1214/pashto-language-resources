"""Fail closed before publishing any scheduled catalog update."""
import json
import subprocess
from pathlib import Path


def check(old, new, report):
    prior, rows = old["resources"], new["resources"]
    def metadata(catalog):
        return {k: v for k, v in catalog.items() if k not in {"resources", "updated_on"}}

    if metadata(old) != metadata(new) or prior != rows[:len(prior)]:
        raise ValueError("Existing records and catalog metadata must be preserved")
    published = [r for r in report["records"] if r["decision"] == "publish"]
    if report["simulation"] is not False or any(
        r["score"] < 80 or r["reason"] != "checks_passed" for r in published
    ):
        raise ValueError("Only passing live decisions can publish")
    approved = sorted(r["id"] for r in published)
    if approved != sorted(r["id"] for r in rows[len(prior):]):
        raise ValueError("Additions must match the live publication decisions")
    if report["catalog"]["count"] != len(rows) or report["history"][report["feed_date"]] != len(rows):
        raise ValueError("Report totals differ from catalog")


if __name__ == "__main__":
    path = "resources/catalog/resources.json"
    check(json.loads(subprocess.check_output(["git", "show", "HEAD:" + path])),
          json.loads(Path(path).read_text(encoding="utf8")),
          json.loads(Path("docs/health.json").read_text(encoding="utf8")))
