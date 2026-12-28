"""Resource identities. Never treat similar titles alone as identical works."""

import re
import unicodedata
from urllib.parse import parse_qs, unquote, urlsplit


def canonical_url(value):
    value = value.strip().rstrip("/")
    try:
        parts = urlsplit(value)
    except ValueError:
        return value
    host = (parts.hostname or "").lower().removeprefix("www.")
    path = unquote(parts.path).strip("/")
    if host == "dataverse.harvard.edu" and path == "dataset.xhtml":
        ids = parse_qs(parts.query).get("persistentId", [])
        if len(ids) == 1 and re.fullmatch(r"doi:10\.7910/DVN/[A-Z0-9]+", ids[0], re.I):
            return "https://doi.org/" + ids[0][4:].lower()
    if host in ("arxiv.org", "export.arxiv.org"):
        match = re.fullmatch(r"(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?", path, re.I)
        if match:
            return "https://arxiv.org/abs/" + match[1]
    if host == "zenodo.org":
        record = re.fullmatch(r"(?:records?/|doi/10\.5281/zenodo\.)(\d+)", path, re.I)
        if record:
            return "https://doi.org/10.5281/zenodo." + record[1]
    if host in ("doi.org", "dx.doi.org"):
        doi = path.lower()
        if re.fullmatch(r"10\.48550/arxiv\.\d{4}\.\d{4,5}(v\d+)?", doi):
            return canonical_url("https://arxiv.org/abs/" + doi.split(".", 2)[2])
        return "https://doi.org/" + doi
    if host == "github.com" and len(path.split("/")) == 2:
        return "https://github.com/" + path.lower().removesuffix(".git")
    if host == "huggingface.co" and re.fullmatch(r"(?:(?:datasets|spaces)/)?[\w.-]+/[\w.-]+(?:/tree/main)?", path):
        path = path.removesuffix("/tree/main")
        return "https://huggingface.co/" + path.lower()
    if host == "huggingface.co" and not parts.query:
        return "https://huggingface.co/" + path.lower()
    return value


def title_key(text):
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()


def citation_key(row):
    authors = row.get("authors") or []
    year = row.get("year")
    if not authors or not year:
        return None
    return (title_key(row["title"]), title_key(str(authors[0])), str(year))
