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
  const snapshots=Object.entries(report.history || {}).sort(([a],[b])=>a.localeCompare(b));
  if(snapshots.length>1){
    const chart=put(target,"details","");
    chart.className="growth";
    const [first,last]=[snapshots[0],snapshots.at(-1)];
    const delta=last[1]-first[1];
    const number=new Intl.NumberFormat(document.documentElement.lang);
    const date=new Intl.DateTimeFormat(document.documentElement.lang,{dateStyle:"medium",timeZone:"UTC"});
    const stamp=day=>date.format(new Date(day+"T00:00:00Z"));
    const label=put(chart,"summary",text("Catalog growth","د لړلیک وده","فہرست میں اضافہ")+" · ");
    put(label,"bdi",
        number.format(first[1])+" → "+number.format(last[1])+" ("+(delta>0?"+":"")+number.format(delta)+")").dir="ltr";
    put(chart,"p",text("Resources listed on each date, including corrections.",
        "د هرې نېټې د سرچینو شمېر، له سمونونو سره.",
        "ہر تاریخ پر درج وسائل کی تعداد، تصحیحات سمیت۔"));
    const max=Math.max(1,...snapshots.map(([,n])=>n));
    const rows=put(chart,"div","");
    rows.className="growth-rows";
    rows.tabIndex=0;
    for(const [day,total] of snapshots.slice().reverse()){
      const row=put(rows,"div","");
      put(row,"time",stamp(day)).dateTime=day;
      const bar=put(row,"span","");
      bar.style.width=(100*total/max)+"%";
      put(row,"strong",number.format(total));
    }
  }
  const labels = {
    publish:text(report.simulation?"Eligible":"Published",report.simulation?"وړ":"خپاره شوي",report.simulation?"اہل":"شائع شدہ"), hold:text("On hold","ځنډول شوي","زیر التوا"),
    exclude:text("Excluded","لرې شوي","خارج"), retry:text("Retry","بیا هڅه","دوبارہ کوشش"),
    enrich:text("Missing data","نیمګړي معلومات","نامکمل معلومات"), defer:text("Next run","بل پړاو","اگلی بار")
  };
  const kind=report.simulation ? text("Simulation · no changes", "ازمایښت · بدلون نشته","آزمائش · کوئی تبدیلی نہیں")
    : text("Daily checks","ورځنۍ کتنه","روزانہ جانچ");
  put(target,"p",kind+" · "+report.feed_date+" · "+report.candidates+" "+text("candidates","نوماندي سرچینې","امیدوار وسائل"));
  for(const r of report.records) if(r.decision==="review") r.decision="hold";
  report.decisions.hold ??= report.decisions.review || 0;
  if(report.rechecks) put(target,"p",report.rechecks.length+" · "+text(
    "Scheduled for automatic rechecks. Entries publish when they qualify. No approval needed.",
    "سرچینې بیا په اتومات ډول کتل کېږي. د شرطونو له پوره کولو وروسته خپرېږي. تایید ته اړتیا نشته.",
    "خودکار جانچ کے لیے مقرر ہیں۔ شرائط پوری ہونے پر خود شائع ہوں گے۔ منظوری درکار نہیں۔"));
  if(report.followup?.length){
    const followup=put(target,"details","");
    put(followup,"summary",text("Published after a second check","له بیا کتنې وروسته خپاره شول","دوبارہ جانچ کے بعد شائع ہوئے")+" · "+report.followup.length);
    for(const record of report.followup) {
      const a=put(put(followup,"div",""),"a",record.title);
      a.href="search/?id="+encodeURIComponent(record.id);
    }
  }
  const bar=put(target,"div","");
  bar.className="health-counts";
  for(const [key,title] of Object.entries(labels)) {
    if(key==="defer" && !report.decisions.defer) continue;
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
    if(report.followup?.some(r=>r.id===record.id)) put(item,"strong"," · "+labels.publish);
    put(item,"small",label(record.source)+" · "+labels[record.decision]+" · "+record.score+"/100 · "+record.reason.replaceAll("_"," ")+
      (record.next_check?" · "+text("Next check","بله کتنه","اگلی جانچ")+" "+record.next_check:""));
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
