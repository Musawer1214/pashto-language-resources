// Publisher strings are inserted as text nodes only.
async function showHealth() {
  const target = document.getElementById("health");
  const text = (en, pa, ur) => ({en, ps:pa, ur})[document.documentElement.lang];
  const put = (parent, tag, value) => {
    const node = document.createElement(tag);
    node.textContent = value;
    parent.append(node);
    return node;
  };
  const heading = text("Catalog health", "د لړلیک وضعیت", "فہرست کی حالت");
  put(target,"h2",heading);
  let report;
  try { report=await get("health.json"); }
  catch { put(target,"p",text("Report unavailable","راپور نشته","رپورٹ دستیاب نہیں")); return; }
  const labels = {
    publish:text("Eligible","وړ","اہل"), review:text("Review","کتنه","جائزہ"),
    exclude:text("Excluded","لرې شوي","خارج"), retry:text("Retry","بیا هڅه","دوبارہ کوشش"),
    enrich:text("Enrich","معلومات زیاتول","مزید معلومات"), defer:text("Deferred","ځنډول شوي","ملتوی")
  };
  const kind=report.simulation ? text("Simulation · no changes", "ازمایښت · بدلون نشته","آزمائش · کوئی تبدیلی نہیں")
    : text("Daily checks","ورځنۍ کتنه","روزانہ جانچ");
  put(target,"p",kind+" · "+report.feed_date+" · "+report.candidates+" "+text("candidates","نوماندي سرچینې","امیدوار وسائل"));
  const bar=put(target,"div","");
  bar.className="health-counts";
  for(const [key,title] of Object.entries(labels)) {
    const item=put(bar,"button","");
    item.dataset.decision=key;
    item.setAttribute("aria-pressed","false");
    put(item,"strong",report.decisions[key] || 0);
    put(item,"span",title);
  }
  if(report.errors.length) put(target,"p",text("Source errors","د سرچینو تېروتنې","ماخذ کی خرابیاں")+" · "+report.errors.join(", "));
  for(const note of report.fallbacks || []) put(target,"p",text("Alternative index","بدیل لړلیک","متبادل فہرست")+" · "+note);
  put(target,"p",text("Select a count to inspect decisions. Select it again to show all.","د پایلو لپاره پر شمېر کلیک وکړئ. د ټولو لپاره بیا کلیک وکړئ.","فیصلے دیکھنے کے لیے تعداد منتخب کریں۔ سب دیکھنے کے لیے دوبارہ منتخب کریں۔"));
  const summary=put(target,"details","");
  put(summary,"summary",text("Why records were held or selected","د ټاکلو او ځنډ لاملونه","انتخاب اور تاخیر کی وجوہات"));
  put(summary,"p",text("Scores measure available evidence. Required checks override the score. Reason codes are shown in English.",
    "نمرې د شواهدو کچه ښيي. لازمي شرطونه لومړیتوب لري. کوډونه په انګلیسي دي.",
    "نمبر دستیاب شواہد کی بنیاد پر ہیں۔ لازمی شرائط کو ترجیح ہے۔ وجوہات کے کوڈ انگریزی میں ہیں۔"));
  const count=put(summary,"p","");
  count.setAttribute("role","status");
  const list=put(summary,"ol","");
  list.tabIndex=0;
  let selected="";
  function filter(key){
    selected=key===selected?"":key;
    let visible=0;
    for(const btn of bar.children) btn.setAttribute("aria-pressed",String(btn.dataset.decision===selected));
    for(const item of list.children){
      item.hidden=!!selected && item.dataset.decision!==selected;
      if(!item.hidden) visible++;
    }
    count.textContent=(labels[selected] || text("All","ټول","تمام"))+" · "+visible;
    list.scrollTop=0;
  }
  bar.onclick=e=>{
    const btn=e.target.closest("button");
    if(btn){ summary.open=true; filter(btn.dataset.decision); }
  };
  for(const record of report.records){
    const item=put(list,"li","");
    item.dataset.decision=record.decision;
    put(item,"bdi",record.title);
    put(item,"small",label(record.source)+" · "+labels[record.decision]+" · "+record.score+"/100 · "+record.reason.replaceAll("_"," "));
  }
  filter("");
  const audit=put(target,"details","");
  put(audit,"summary",text("Catalog audit","د لړلیک ارزونه","فہرست کا جائزہ")+" · "+report.catalog.count);
  const flags=report.catalog.flags;
  for(const [key,title] of [
    ["missing_tasks",text("Missing tasks","ناټاکلې دندې","کام درج نہیں")],
    ["missing_license",text("Missing license outside papers","له مقالو پرته د جواز نشتوالی","مقالات کے علاوہ لائسنس درج نہیں")],
    ["check_language",text("Check language coverage","د ژبې ملاتړ وڅېړئ","زبان کی تصدیق درکار ہے")],
    ["matching_title",text("Records with matching titles","ورته سرلیکونه","مشابہ عنوانات")]]){
    put(audit,"div",title+" · "+(flags[key] || 0));
  }
  const download=put(target,"a",text("Download full report","بشپړ راپور ښکته کړئ","مکمل رپورٹ ڈاؤن لوڈ کریں")+" · JSON ↓");
  download.href="health.json";
  download.download="health.json";
}
