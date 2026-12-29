// Shared by the technical catalog and paper search. Keep distinct Pashto letters.
function searchText(value) {
  return value.normalize("NFC").toLowerCase().replace(/[\u0640\u064b-\u065f]/gu, "")
    .replace(/[\u200c\u200d]/gu, " ").trim();
}

function catalogMatch(text, query) {
  const aliases = new Map([
    ["لغت", ["dictionary", "lexicon"]], ["ترجمہ", ["translation", "mt"]],
    ["مشینی ترجمہ", ["machine translation", "mt"]], ["آواز کی شناخت", ["speech recognition", "asr"]],
    ["متن سے آواز", ["speech synthesis", "tts"]], ["متن کی شناخت", ["ocr"]],
    ["ڈیٹا سیٹ", ["dataset"]], ["ماڈل", ["model"]], ["مقالہ", ["paper"]],
    ["ژباړه", ["translation", "mt"]], ["قاموس", ["dictionary", "lexicon"]],
    ["د غږ پېژندنه", ["speech recognition", "asr"]],
    ["د وینا پېژندنه", ["speech recognition", "asr"]],
    ["د وینا تولید", ["speech synthesis", "tts"]],
    ["ډاټاسټ", ["dataset"]], ["ماډل", ["model"]]
  ]);
  const terms = searchText(query).split(/\s+/).filter(word =>
    !["pashto", "pukhto", "pakhto", "pushto", "پښتو", "پشتو", "ps", "pus"].includes(word)
  ).join(" ");
  const normalized = searchText(text);
  const words = normalized.split(/[^\p{L}\p{N}]+/u);
  if (aliases.has(terms)) {
    return aliases.get(terms).some(t => t.length <= 3 ? words.includes(t) : normalized.includes(t));
  }
  return terms.split(" ").every(t => normalized.includes(t));
}

// Publication and repository creation are comparable for browsing. Keep edits and intake separate.
function primaryDate(metadata = {}) {
  return metadata.published || metadata.created || "";
}

function compareDates(a, b, newest) {
  const left = primaryDate(a.metadata), right = primaryDate(b.metadata);
  if (!left || !right) return Number(Boolean(right)) - Number(Boolean(left));
  return (newest ? -1 : 1) * left.localeCompare(right);
}

function searchableMetadata(m = {}) {
  const values = [m.published, m.created, m.updated, m.owner, m.venue, m.doi, m.library,
    m.programming, m.version, m.rows, m.authors, m.activities, m.metrics, m.base_models,
    m.datasets, m.topics, m.formats, Object.keys(m.splits || {})].flat().join(" ");
  return values + " " + values.replace(/[-_/]/g, " ");
}
