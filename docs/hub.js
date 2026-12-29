"use strict";
const page = document.body.dataset.page;
const home = page === "home";
const papers = page === "papers";
const base = home ? "./" : "../";
const repo = "https://github.com/Musawer1214/pashto-language-resources";
const params = new URLSearchParams(location.search);
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
function read(key) { try { return localStorage.getItem(key); } catch { return null; } }
function write(key, value) { try { localStorage.setItem(key,value); } catch { /* session only */ } }
const storage = papers ? "pashto-paper-search-saved" : "pashto-resource-search-saved";
let saved = new Set();
try { saved = new Set(JSON.parse(read(storage) || "[]")); } catch { /* malformed legacy storage */ }
const languages = {en:"English", ps:"پښتو", ur:"اردو"};
const requested = params.get("lang") || read("hub-lang");
let lang = Object.hasOwn(languages, requested) ? requested : "en";
const t = (en, pa) => lang === "ps" ? pa : lang === "ur" ? urdu[en] ?? en : en;
if (params.has("lang")) write("hub-lang",lang);
const labels = {
  "text-generation":["Text generation","د متن تولید"],"fill-mask":["Masked word prediction","د پټې کلمې اټکل"],
  linguistics:["Linguistics","ژبپوهنه"],speech:["Speech","وینا"],typography:["Typography","لیکبڼې"],
  recognition:["Handwriting","لاسلیکلي متنونه"],
  dataset:["Dataset","د معلوماتو ټولګه"], model:["Model","ماډل"], paper:["Paper","مقاله"],
  project:["Project","پروژه"], code:["Code","کوډ"], tool:["Tool","وسیله"], benchmark:["Benchmark","د ارزونې معیار"],
  asr:["Speech recognition","د غږ پېژندنه"],tts:["Speech synthesis","د وینا تولید"],
  dictionary:["Dictionary","قاموس"],lexicography:["Lexicography","قاموس لیکنه"],ocr:["Text recognition","د لیکنې پېژندنه"],
  mt:["Machine translation","ماشیني ژباړه"],translation:["Translation","ژباړه"],llm:["Large language models","لوی ژبني ماډلونه"],
  nlp:["Language processing","د ژبې پروسس"],research:["Research","څېړنه"],literature:["Literature","ادبیات"],
  education:["Education","زده کړه"],tooling:["Tooling","وسیلې"],benchmarking:["Evaluation","ارزونه"],demo:["Demo","بېلګه"],
  "pos-tagging":["Part-of-speech tagging","د کلمو د ډولونو نښه کول"],ner:["Named entities","نومول شوي توکي"],
  sentiment:["Sentiment analysis","د احساساتو شننه"], Unknown:["Unknown","نامعلوم"],
  open:["Open","پرانیستی"],restricted:["Restricted","محدود"],gated:["Approval required","اجازې ته اړتیا لري"],
  reviewed:["Reviewed","کتل شوی"],evaluated:["Evaluated","ارزول شوی"],reproduced:["Reproduced","بیا ازمویل شوی"],
  proprietary:["Proprietary","اختصاصي"],other:["Other","نور"]
};
const publishers = {huggingface:"Hugging Face",github:"GitHub",gitlab:"GitLab",datacite:"DataCite",
  kaggle:"Kaggle",arxiv:"arXiv",openalex:"OpenAlex",crossref:"Crossref",zenodo:"Zenodo",dataverse:"Dataverse"};
const label = key => Object.hasOwn(labels,key) ? t(...labels[key]) : Object.hasOwn(publishers,key) ? publishers[key] : key;
const tasks = r => [...r.tasks,...(r.suggested_tasks || [])];
const link = (url, title) => `<a href="${esc(url)}">${esc(title)} ↗</a>`;
const change = (key,value) => value ? params.set(key,value) : params.delete(key);
function sync() { history.replaceState(null,"",location.pathname+(params.size ? "?"+params : "")+location.hash); }
function header() {
  document.documentElement.lang=lang;
  document.documentElement.dir=lang === "en" ? "ltr" : "rtl";
  document.title=t("Pashto Resources","د پښتو سرچینې")+" · "+(home?t("Home","کورپاڼه"):papers?t("Papers","مقالې"):t("Search","لټون"));
  return `<a class="skip" href="#main">${t("Skip to content","منځپانګې ته لاړ شئ")}</a>
  <header><a class="logo" href="${base}"><img src="${base}loop.svg" width="46" height="38" alt="">${t("Pashto Resources","د پښتو سرچینې")}</a>
  <nav><a href="${base}search/" class="${page==="search"?"active":""}">${t("Resources","سرچینې")}</a>
  <a href="${base}papers/" class="${papers?"active":""}">${t("Papers","مقالې")}</a>
  <a href="${base}#compare">${t("Benchmarks","ارزونې")}</a>
  <a href="${base}#health">${t("Catalog health","د لړلیک وضعیت")}</a>
  <a href="${base}#join">${t("Contribute","ګډون")}</a></nav>
  <select id="language" aria-label="Language · ژبه · زبان">
    ${Object.entries(languages).map(([code,name])=>`<option lang="${code}" value="${code}" ${code===lang?"selected":""}>${name}</option>`).join("")}
  </select></header>`;
}
function searchBox() {
  return `<form id="find" action="${base}search/" role="search">
    <input id="q" name="q" type="search" dir="auto" autocomplete="off" aria-label="${t("Search","لټون")}"
      placeholder="${t("Try Whisper, OCR or a dictionary…","قاموس، ژباړه یا د غږ پېژندنه…")}" value="${esc(params.get("q"))}">
    <button class="primary">${t("Search","لټون")}</button></form>`;
}
let data, comparison, tech, research;
function landing() {
  const items = [...tech.resources,...research.resources];
  const cards = [
    ["dataset",t("Datasets","د معلوماتو ټولګې"),"search/?category=dataset"],
    ["model",t("Models","ماډلونه"),"search/?category=model"],
    ["paper",t("Research papers","څېړنیزې مقالې"),"papers/"],
    ["project",t("Projects","پروژې"),"search/?category=project"]
  ];
  return `<section class="hero">
    <img class="specimen" src="mountains.svg" alt="">
    <div class="eyebrow">${items.length} ${t("catalog records","ثبت شوې سرچینې")} · <bdi>${tech.generated_on.slice(0,10)}</bdi></div>
    <h1>${t("Pashto language resources","د پښتو ژبې سرچینې")}</h1>
    <p>${t("Explore speech, writing and translation technology for Pashto.","د پښتو وینا، لیکنې او ژباړې لپاره ټکنالوژي ومومئ.")}</p>
    ${searchBox()}
    <div class="shortcuts">${["asr","tts","ocr","dictionary"].map(k=>`<a href="search/?task=${k}">${label(k)}</a>`).join("")}</div>
  </section>
  <div class="tiles">${cards.map(([k,title,url])=>`<a href="${url}"><strong>${items.filter(r=>r.category===k).length}</strong>${title} ↗</a>`).join("")}</div>
  <section id="compare"><div><h2>${t("Compare model results","د ماډلونو پایلې پرتله کړئ")}</h2>
  <p>${t("Published results from two studies. These scores have not been independently rerun here. Compare models within a study only. Lower error rates are better.","دا د دوو خپرو شویو څېړنو پایلې دي. دلته ازموینې بیا نه دي ترسره شوې. ماډلونه یوازې د یوې څېړنې دننه پرتله کړئ. د تېروتنې ټیټه کچه غوره ده.")}</p>
  <div class="choices"><select id="study" aria-label="${t("Study","څېړنه")}"><option value="asr">FLEURS · ${label("asr")}</option><option value="ocr">PsOCR · ${label("ocr")}</option></select>
  <select id="metric" aria-label="${t("Rank by","ترتیب")}"><option value="wer">${t("Word error rate","د کلمو تېروتنې")} (WER)</option><option value="cer">${t("Character error rate","د تورو تېروتنې")} (CER)</option></select></div>
  </div><div id="scores" aria-live="polite"></div></section>
  <section id="health"></section>
  <section id="join"><h2>${t("Help improve the catalog","د لړلیک په ښه کولو کې مرسته وکړئ")}</h2>
  <p>${items.filter(r=>r.tasks.length).length} ${t("records have assigned tasks","سرچینې ټاکلې دندې لري")} · ${items.filter(r=>r.license).length} ${t("have license information","د جواز معلومات لري")}</p>
  <p>${t("Check one record against its source. Include the ID and evidence in your suggestion. Matching titles can be different editions.","یوه سرچینه له اصلي پاڼې سره پرتله کړئ. په وړاندیز کې پېژند او ثبوت ولیکئ. ورته سرلیکونه کېدای شي بېلابېلې نسخې وي.")}</p>
  <div class="choices"><button id="queue">${t("Download review CSV","د کتنې لړلیک ښکته کړئ")} ↓</button>
  ${link(repo+"/issues/new?template=resource_addition.md",t("Suggest a resource","سرچینه وړاندیز کړئ"))}
  ${link(repo+"/blob/main/community/campus.md",t("Campus guide","د پوهنتون لارښود"))}
  ${link(repo+"/graphs/contributors",t("Contributors","ګډونوال"))}</div>
  <p>${t("Community spotlight","د ټولنې ونډه")} · ${link(repo+"/pull/71","Aziz0346")} · <a href="search/?id=pushto-dictionary-1000-words">${t("1,000-word dictionary sample","د قاموس د زرو کلمو بېلګه")}</a></p>
  <p>${t("Guides","لارښودونه")} · <a href="pashto_datasets.html">${t("Datasets","د معلوماتو ټولګې")}</a> · <a href="pashto_asr.html">ASR</a> · <a href="pashto_tts.html">TTS</a></p></section>`;
}
function scores() {
  const asr=$("study").value==="asr", study=comparison[$("study").value], metric=$("metric").value;
  const ranked=[...study.results].sort((a,b)=>a[metric]-b[metric]);
  const max=ranked.at(-1)[metric];
  const note=asr?t("Read Pashto speech, basic normalization, flagged clips excluded. Training data differs across models. Small gaps may fall within uncertainty.","لوستل شوې پښتو وینا، بنسټیز سمون او د نښه شویو غږونو ایستل. د روزنې معلومات توپیر لري. واړه توپیرونه ښايي د اټکل په حدودو کې وي."):
    t("Zero-shot recognition on 10,000 synthetic Pashto images. Insertions can raise error rates above 100%.","پر لس زره مصنوعي پښتو انځورونو له مخکینیو بېلګو پرته ازموینه. اضافي توري یا کلمې د تېروتنې کچه له ۱۰۰ سلنې لوړولی شي.");
  $("scores").innerHTML=`<p>${note}</p><table><thead><tr><th>${label("model")}</th><th>WER</th><th>CER</th></tr></thead><tbody>
  ${ranked.map(r=>`<tr><td><bdi>${esc(r.model)}</bdi><div class="bar" style="width:${100*r[metric]/max}%"></div></td><td class="${metric==="wer"?"metric":""}">${r.wer}%</td><td class="${metric==="cer"?"metric":""}">${r.cer}%</td></tr>`).join("")}</tbody></table>
  <p>${link(study.url,t("Original study · Table 4","اصلي څېړنه · څلورم جدول"))} · <a href="comparisons.json" download>JSON ↓</a></p>`;
}
const metaLabels = {
  published: ["Published","خپور شوی","اشاعت"], created: ["Created","جوړ شوی","تخلیق"],
  updated: ["Updated","تازه شوی","تازہ کاری"], added: ["Added to hub","لړلیک ته ورزیات شوی","فہرست میں شامل"],
  unknown: ["Date unavailable","نېټه نشته","تاریخ دستیاب نہیں"],
  checked: ["Metadata checked","معلومات کتل شوي","معلومات کی جانچ"],
  authors: ["Authors","لیکوالان","مصنفین"], owner: ["Account","حساب","اکاؤنٹ"],
  venue: ["Publication","خپرونه","اشاعتی ذریعہ"], doi: ["DOI","DOI","DOI"],
  rows: ["Rows","کتارونه","قطاریں"], splits: ["Splits","برخې","تقسیم"],
  programming: ["Programming language","د پروګرام لیکلو ژبه","پروگرامنگ زبان"],
  formats: ["File types","د دوتنو ډولونه","فائل کی اقسام"], library: ["Framework","چوکاټ","فریم ورک"],
  version: ["Version","نسخه","نسخہ"], datasets: ["Datasets used","کارول شوې ټولګې","استعمال شدہ ڈیٹا سیٹ"],
  activities: ["Publisher tasks","د خپروونکي دندې","ناشر کے درج کردہ کام"],
  base_models: ["Base models","بنسټیز ماډلونه","بنیادی ماڈل"], metrics: ["Metrics","معیارونه","پیمانے"],
  topics: ["Topics","موضوعات","موضوعات"], provider: ["Metadata source","د معلوماتو سرچینه","معلومات کا ماخذ"],
  year: ["All years","ټول کلونه","تمام سال"], newest: ["Newest first","لومړی نوي","تازہ ترین پہلے"],
  oldest: ["Oldest first","لومړی زاړه","قدیم ترین پہلے"], format: ["All file types","ټول ډولونه","تمام فائل اقسام"],
  archived: ["Archived","خوندي شوې زېرمه","آرکائیو شدہ"], noDate: ["Undated","بې نېټې","بغیر تاریخ"],
  activity: ["Publisher tasks","د خپروونکي دندې","ناشر کے درج کردہ کام"]
};
function ml(key) { return metaLabels[key][{en:0,ps:1,ur:2}[lang]]; }
function displayDate(raw) {
  if (!raw || raw.length===4) return raw;
  const parts=raw.split("-").map(Number);
  return new Intl.DateTimeFormat(lang,{year:"numeric",month:"short",day:parts.length===3?"numeric":undefined,
    timeZone:"UTC",calendar:"gregory"}).format(new Date(Date.UTC(parts[0],parts[1]-1,parts[2]||1)));
}
function cardInfo(m={}) {
  const first=m.published?"published":m.created?"created":"";
  const dates=first?[first]:[];
  if(m.created && first==="published") dates.push("created");
  if(m.updated && !dates.some(k=>m[k]===m.updated)) dates.push("updated");
  if(!dates.length && m.added) dates.push("added");
  const dateText=dates.map(k=>ml(k)+' <time datetime="'+esc(m[k])+'">'+esc(displayDate(m[k]))+'</time>');
  if(!first && !m.updated) dateText.unshift(ml("unknown"));
  const byline=m.authors?.length?m.authors.slice(0,2).join(", ")+(m.authors.length>2?" …":""):m.owner;
  const line=[byline,m.venue || m.programming || m.library,
    m.rows!=null?m.rows.toLocaleString(lang)+" "+ml("rows").toLowerCase():null,m.formats?.slice(0,3).join(" · "),
    m.archived?ml("archived"):null].filter(Boolean);
  return '<div class="record-date">'+dateText.join(" · ")+'</div>'+
    (line.length?'<div class="record-facts">'+line.map(v=>"<bdi>"+esc(v)+"</bdi>").join(" · ")+"</div>":"");
}
function metadataFields(m={}) {
  const source={hf:"Hugging Face",s2:"Semantic Scholar",github:"GitHub",arxiv:"arXiv",openalex:"OpenAlex",
    datacite:"DataCite",crossref:"Crossref",zenodo:"Zenodo",figshare:"Figshare",kaggle:"Kaggle",halle:"Halle"};
  return ["published","created","updated","authors","owner","venue","doi","activities","programming","library",
    "version","rows","splits","formats","base_models","datasets","metrics","topics","provider","checked","added"]
    .map(k=>{
      let value=m[k];
      if(value!=null) {
        if(["published","created","updated","checked","added"].includes(k)) value=displayDate(value);
        if(k==="rows") value=value.toLocaleString(lang);
        if(k==="splits") value=Object.entries(value).map(([name,n])=>name+" "+n.toLocaleString(lang)).join(" · ");
        if(k==="provider") value=source[value] || value;
        if(Array.isArray(value)) value=value.join(", ");
      }
      return [ml(k),value];
    });
}

function catalog() {
  const filters = {
    category:[t("All categories","ټول ډولونه"),data.map(r=>r.category)],
    task:[t("All tasks","ټولې دندې"),data.flatMap(tasks)],
    source:[t("All sources","ټولې سرچینې"),data.map(r=>r.source)],
    license:[t("All licenses","ټول جوازونه"),data.map(r=>r.license || "Unknown")],
    mode:[t("All records","ټول توکي"),["saved","verified","automated_verified","missing"]],
    year:[ml("year"),data.map(r=>primaryDate(r.metadata).slice(0,4)||"noDate")],
    ...(!papers?{
      format:[ml("format"),data.flatMap(r=>r.metadata?.formats||[])],
      activity:[ml("activity"),data.flatMap(r=>r.metadata?.activities||[])]
    }:{}),
    sort:[t("Default order","اصلي ترتیب"),["newest","oldest","title","reverse"]]
  };
  const names={newest:ml("newest"),oldest:ml("oldest"),noDate:ml("noDate"),saved:t("Saved","خوندي شوي"),verified:t("Standard","عادي"),automated_verified:t("Automated","اتومات"),missing:t("Missing tasks","بې دندې"),title:t("Title A–Z","سرلیک الفبايي"),reverse:t("Title Z–A","سرلیک سرچپه")};
  return `<section class="hero compact"><h1>${papers?t("Research papers","څېړنیزې مقالې"):t("Explore resources","سرچینې ولټوئ")}</h1>
  ${searchBox()}</section>
  <div class="filters">${Object.entries(filters).map(([k,[name,values]])=>`<select id="${k}" aria-label="${name}"><option value="">${name}</option>
    ${[...new Set(values)].sort((a,b)=>k==="year"?(a==="noDate"?1:b==="noDate"?-1:b.localeCompare(a)):a.localeCompare(b)).map(v=>`<option value="${esc(v)}" ${params.get(k)===v?"selected":""}>${esc(Object.hasOwn(names,v)?names[v]:label(v))}</option>`).join("")}</select>`).join("")}</div>
  <div class="choices"><strong id="count" role="status"></strong>
  <button id="clear">${t("Reset","پاکول")}</button><button id="copy">${t("Copy link","تړونی کاپي کړئ")}</button>
  <button id="view">${t("List / grid","لړلیک / جال")}</button><a href="resources.json" download>JSON ↓</a></div>
  <details class="note"><summary>${t("How records are checked","سرچینې څنګه کتل کېږي؟")}</summary><p>${t("Standard and automated labels describe intake, not human approval. Suggestions come from titles. Check original terms before reuse.","عادي او اتومات د ثبت ډول ښيي، د انسان تایید نه دی. وړاندیزونه له سرلیکونو اخیستل کېږي. د بیا کارولو مخکې اصلي شرایط وګورئ.")}</p></details>
  <div id="results"></div><button id="more">${t("Show more","نور وښایئ")}</button>
  <dialog id="detail" aria-labelledby="detail-title"></dialog>`;
}
let limit=24;
function summary(r) {
  if (lang !== "en" || r.quality_flags.includes("generic_summary") || /^Candidate /i.test(r.summary))
    return "";
  return esc(r.summary);
}
function results() {
  const v=k=>$(k)?.value || "";
  const mode=v("mode");
  const list=data.filter(r=>
    (!v("year") || (primaryDate(r.metadata).slice(0,4)||"noDate")===v("year")) &&
    (!v("format") || r.metadata?.formats?.includes(v("format"))) &&
    (!v("activity") || r.metadata?.activities?.includes(v("activity"))) &&
    (!v("category") || r.category===v("category")) &&
    (!v("task") || tasks(r).includes(v("task"))) &&
    (!v("source") || r.source===v("source")) &&
    (!v("license") || (r.license || "Unknown")===v("license")) &&
    (!mode || (mode==="saved" ? saved.has(r.id) : mode==="missing" ? !r.tasks.length : mode===r.review_state)) &&
    catalogMatch([searchableMetadata(r.metadata),r.id,r.title,r.summary,r.source,r.category,label(r.category),r.primary_use,r.evidence_text,r.dialect,r.domain,r.license,...r.tags,...r.markers,...tasks(r),...tasks(r).map(label)].join(" "), v("q"))
  );
  if(["newest","oldest"].includes(v("sort"))) list.sort((a,b)=>compareDates(a,b,v("sort")==="newest"));
  else if(v("sort")) list.sort((a,b)=>(v("sort")==="reverse"?-1:1)*a.title.localeCompare(b.title));
  else list.sort((a,b)=>Number(b.review_state==="verified")-Number(a.review_state==="verified"));
  $("count").textContent=list.length+" / "+data.length+" "+t("results","پایلې");
  $("more").hidden=list.length<=limit;
  $("results").className=params.get("view")==="list"?"list":"";
  $("results").innerHTML=list.slice(0,limit).map(r=>`<article class="resource-card">
    <div class="line"><span class="tag">${label(r.category)}</span>
    <button data-save="${esc(r.id)}" aria-pressed="${saved.has(r.id)}">${saved.has(r.id)?t("★ Saved","★ خوندي شو"):t("☆ Save","☆ خوندي کړئ")}</button></div>
    <div class="record-heading"><h2 dir="auto"><a href="?id=${encodeURIComponent(r.id)}" data-id="${esc(r.id)}">${esc(r.title)}</a></h2>
    ${cardInfo(r.metadata)}</div>
    ${summary(r)?`<p dir="auto">${summary(r)}</p>`:""}
    <div class="tags">${r.suggested_tasks?.length?t("Suggested · ","وړاندیز · "):""}${tasks(r).map(k=>`<a href="?task=${encodeURIComponent(k)}">${esc(label(k))}</a>`).join(" ")}</div>
    <small>${esc(label(r.source))} · ${esc(label(r.license || "Unknown"))} · ${r.review_state==="verified"?t("Standard","عادي"):t("Automated","اتومات")}</small>
    <div class="line"><button data-id="${esc(r.id)}">${t("Details","نور معلومات")}</button>${link(r.url,t("Source","اصلي پاڼه"))}</div></article>`).join("") ||
    `<p>${t("No matches. Reset filters or try a shorter phrase.","پایله ونه موندل شوه. چاڼونه پاک کړئ یا لنډه جمله ولیکئ.")}</p>`;
}
function detail(id) {
  const r=data.find(row=>row.id===id);
  const d=$("detail");
  d.innerHTML=`<form method="dialog"><button>${t("Close","تړل")} ×</button></form>`;
  if (!r) d.innerHTML+=`<h2 id="detail-title">${t("Record unavailable","توکی نشته")}</h2>`;
  else {
    const fields=[
      ...metadataFields(r.metadata),
      [t("ID","پېژند"),r.id],[t("Original description","اصلي تشریح"),!summary(r)?r.summary:null],[t("Category","ډول"),label(r.category)],
      [t("Assigned tasks","ټاکلې دندې"),r.tasks.map(label).join(", ")],
      [t("Suggested","وړاندیز"),r.suggested_tasks?.map(label).join(", ")],
      [t("License","جواز"),label(r.license || "Unknown")],
      [t("Access","لاسرسی"),label(r.access_type || "Unknown")],
      [t("Dialect","ګړدود"),r.dialect],[t("Script","لیکدود"),r.script],[t("Domain","برخه"),r.domain],
      [t("Use","کارونه"),r.quality_flags.includes("placeholder_primary_use")?null:r.primary_use],
      [t("Pashto evidence","د پښتو شواهد"),r.evidence_text]
    ];
    d.innerHTML+=`<h2 id="detail-title" dir="auto">${esc(r.title)}</h2><p dir="auto">${summary(r)}</p>
      <dl>${fields.filter(([,v])=>v).map(([k,v])=>`<dt>${k}</dt><dd dir="auto">${esc(v)}</dd>`).join("")}</dl>
      <div class="choices">${link(r.url,t("Source","سرچینه"))} ${r.evidence_url!==r.url?link(r.evidence_url,t("Evidence","شواهد")):""}
      ${r.license_url && r.license_url!==r.url?link(r.license_url,t("Terms","شرایط")):""}
      ${r.review?link(r.review.evidence_url,[label(r.review.stage),r.review.reviewer,r.review.date].join(" · ")):""}
      <button id="share">${t("Copy link","تړونی کاپي کړئ")}</button></div>`;
    $("share").onclick=copy;
  }
  d.showModal();
  d.scrollTop=0;
}
async function copy(event) {
  try { await navigator.clipboard.writeText(location.href); event.target.textContent=t("Copied","کاپي شو"); }
  catch { window.prompt(t("Copy this address","دا پته کاپي کړئ"),location.href); }
}
function refresh() {
  for(const key of ["q","category","task","source","license","mode","sort","year","format","activity"]) change(key,$(key)?.value);
  sync(); limit=24; results();
}
function bind() {
  $("find").onsubmit=e=>{ e.preventDefault(); refresh(); };
  $("q").oninput=refresh;
  document.querySelectorAll(".filters select").forEach(el=>el.onchange=refresh);
  $("copy").onclick=copy;
  $("view").onclick=()=>{ change("view",params.get("view")==="list"?"":"list"); sync(); results(); };
  $("clear").onclick=()=>{ document.querySelectorAll("#q,.filters select").forEach(el=>el.value="");refresh(); };
  $("more").onclick=()=>{const n=limit;limit+=24;results();$("results").children[n]?.querySelector("button").focus();};
  $("results").onclick=e=>{
    const {save,id}=e.target.dataset;
    if(save){
      if(saved.has(save)) saved.delete(save); else saved.add(save);
      write(storage,JSON.stringify([...saved])); results();
      document.querySelector('[data-save="'+CSS.escape(save)+'"]')?.focus();
    }
    if(id){e.preventDefault(); change("id",id);sync();detail(id);}
  };
  $("detail").onclose=()=>{change("id","");sync();};
  results();
  if(params.get("id")) detail(params.get("id"));
}
function render() {
  $("app").innerHTML=header()+`<main id="main">${home?landing():catalog()}</main>
    <footer><a dir="ltr" href="https://heelalabs.github.io/?lang=${lang}">Heela Labs · هیله</a> · ${link(repo,"GitHub")} · ${link(repo+"/blob/main/CONTRIBUTING.md",t("Contribution guide","د ګډون لارښود"))} · ${link(repo+"/blob/main/CITATION.cff",t("Cite","حواله"))}</footer>`;
  if(lang!=="en"){
    document.querySelectorAll('a[href]').forEach(anchor=>{
      const url=new URL(anchor.href);
      if(url.origin===location.origin && url.pathname.endsWith("/")){
        url.searchParams.set("lang",lang);
        anchor.href=url.href;
      }
    });
  }
  if(home) {
    const hidden=document.createElement("input");
    hidden.type="hidden"; hidden.name="lang"; hidden.value=lang;
    $("find").append(hidden);
  }
  $("language").onchange=()=>{
    const study=$("study")?.value, metric=$("metric")?.value;
    lang=$("language").value;
    write("hub-lang",lang);
    change("lang",lang);
    sync();
    render();
    if(home){$("study").value=study; $("metric").value=metric; scores();}
    $("language").focus();
  };
  if(home){
    $("study").onchange=$("metric").onchange=scores;
    scores();
    $("queue").onclick=downloadQueue;
    showHealth().then(()=>{
      if(["#compare","#join","#health"].includes(location.hash)) $(location.hash.slice(1)).scrollIntoView();
    });
  } else bind();
}
async function get(path) {
  const res=await fetch(path);
  if(!res.ok) throw Error(path);
  return res.json();
}
function downloadQueue() {
  const all=[...tech.resources,...research.resources];
  const titles = new Map();
  const key = r => r.title.trim().toLowerCase().normalize("NFC");
  for (const r of all) titles.set(key(r), (titles.get(key(r)) || 0) + 1);
  const rows = [["ID", "Title", "URL", "Category", "License", "Tasks", "Task suggestions", "Compare same title", "Flags"]];
  for (const r of all) {
    if (r.license && r.tasks.length && titles.get(key(r)) === 1 && !r.quality_flags.length) continue;
    rows.push([r.id, r.title, r.url, r.category, r.license || "Unknown", r.tasks.join("|"),
      (r.suggested_tasks || []).join("|"), titles.get(key(r)) > 1 ? "yes" : "", r.quality_flags.join("|")]);
  }
  const quote = value => '"' + (/^[\s]*[=+@-]/.test(value) ? "'" : "") + value.replaceAll('"', '""') + '"';
  const csv = rows.map(row => row.map(quote).join(",")).join("\r\n");
  const link = document.createElement("a");
  link.download = "pashto-review.csv";
  link.href = URL.createObjectURL(new Blob(["\ufeff", csv], {type:"text/csv;charset=utf-8"}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
async function start() {
  if(home) [tech,research,comparison]=await Promise.all(["search/resources.json","papers/resources.json","comparisons.json"].map(get));
  else data=(await get("resources.json")).resources;
  render();
}
start().catch(error=>{
  console.error(error);
  $("app").innerHTML='<p>Catalog unavailable · لړلیک نشته · فہرست دستیاب نہیں</p><button onclick="location.reload()">Retry · بیا هڅه وکړئ · دوبارہ کوشش کریں</button> '+link(repo,"GitHub");
});
