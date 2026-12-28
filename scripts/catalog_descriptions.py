"""Produce factual catalog descriptions without promoting inferred topics into tasks."""
from urllib.parse import urlsplit

from scripts.generate_resource_views import suggested_tasks
from scripts.resource_quality import resource_has_generic_summary, resource_has_placeholder_primary_use

TOPICS = {
    "asr": "speech recognition", "tts": "speech synthesis", "mt": "machine translation",
    "ocr": "optical character recognition", "llm": "language modeling", "nlp": "text processing",
    "ner": "named entity recognition", "recognition": "handwriting recognition",
    "pos-tagging": "part-of-speech tagging", "dictionary": "dictionary lookup",
    "sentiment": "sentiment analysis", "speech": "speech data",
}
USES = {
    "dataset": "Check the language split and sampling method",
    "model": "Check the model card and evaluation results",
    "paper": "Consult the paper and its references",
    "tool": "Check installation and supported inputs",
    "project": "Inspect the project documentation and examples",
    "code": "Inspect the implementation and dependencies",
    "benchmark": "Compare evaluation protocols and test sets",
}


def describe(row):
    confirmed = row.get("tasks") or []
    topics = confirmed or suggested_tasks(row)
    topic = ", ".join(TOPICS.get(k, k.replace("-", " ")) for k in topics[:3])
    site = (urlsplit(row["url"]).hostname or row["source"]).removeprefix("www.")
    if topic and (resource_has_placeholder_primary_use(row)
                  or row["primary_use"].startswith(("Explore Pashto ", "Cataloged Pashto resource discovered"))):
        row["primary_use"] = USES[row["category"]] + (" for " if confirmed else " for possible relevance to ") + topic + "."
    if resource_has_generic_summary(row) or row["summary"].startswith("Candidate record returned from"):
        details = []
        if topic:
            details.append(("Tasks" if confirmed else "Title suggests") + " — " + topic)
        if row.get("license"):
            details.append("License — " + row["license"])
        if row.get("year"):
            details.append("Published in " + str(row["year"]))
        if details:
            row["summary"] = f"{row['category'].capitalize()} on {site}. " + ". ".join(details) + "."
    return row
