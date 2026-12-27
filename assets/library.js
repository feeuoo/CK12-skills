"use strict";

let shown = 25;
let libraryRows, libraryLoading = false;
const libraryKinds = {
  "课程合集": ["国家平台", "高校慕课", "B站", "课程"],
  "教材合集": ["分册", "书目", "教材", "教材入口", "用书目录", "教学指南", "补充读本"],
  "考卷合集": ["真题", "试卷目录", "评析"],
};
const libraryProvinces = "北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 西藏 陕西 甘肃 青海 宁夏 新疆".split(" ");
const libraryAliases = {
  "政治":"pol", "道法":"pol", "生物":"bio", "美术":"art", "音乐":"art", "技术":"tech",
  "生活语文":"ch", "生活数学":"math"
};
const libraryJoint = {
  "黑吉辽蒙":["黑龙江","吉林","辽宁","内蒙古"],
  "陕晋青宁":["陕西","山西","青海","宁夏"]
};

function libraryRegions(region) {
  for(const [prefix,names] of Object.entries(libraryJoint)) {
    if(region.startsWith(prefix))return names;
  }
  if(/^(全国|新课标|新高考|新Ⅰ|新Ⅱ)/.test(region))return ["全国"];
  return region.split("、").map(place=>libraryProvinces.find(p=>place.startsWith(p))||place);
}

function libraryUrl(url) {
  return typeof url==="string" && /^https?:\/\//i.test(url);
}

function libraryIndex() {
  const byId = new Map([...CK.sources, ...CK.books].map(r=>[r.id,r]));
  for(const r of window.CK_PAPERS || []) {
    const old=byId.get(r.id);
    byId.set(r.id,old ? {...old,...r} : r);
  }
  const names = new Map(CK.subjects.flatMap(s=>s.name.split("／").map(n=>[n,s.code])));
  libraryRows=Array.from(byId.values(),r=>{
    const codes = new Set([r.code,...(r.codes||[])]);
    for(const name of r.subject.split("、"))codes.add(names.get(name)||libraryAliases[name]);
    const answers=[r.answers].flat().filter(libraryUrl);
    const analysis=libraryUrl(r.analysis);
    const bound=!!r.question_pages && r.title.includes("含答案");
    const searchable=[r.title,r.kind,r.stage,r.subject,r.year,r.region,r.note,r.publisher,
      r.grades,r.volumes,r.provider,r.stage==="普高"?"高中":""].join(" ").toLowerCase();
    return {r,codes,answers,analysis,bound,searchable,regions:libraryRegions(r.region)};
  });
}

function libraryLoadPapers() {
  if(libraryLoading || Array.isArray(window.CK_PAPERS))return;
  libraryLoading=true;
  $("libRetry").hidden=true;
  const script=document.createElement("script");
  script.src="assets/papers.js";
  script.onload=script.onerror=()=>{
    libraryLoading=false;
    if(Array.isArray(window.CK_PAPERS))libraryIndex();
    else $("libRetry").hidden=false;
    script.remove();
    search();
  };
  document.head.append(script);
}

function libraryReset(kind="全部",stage="",query="") {
  $("search").value=query;
  $("kind").value=kind;
  $("libStage").value=stage;
  for(const id of ["libCode","libYear","libRegion","libAnswers"])$(id).value="";
  shown=25;
}

function openExamLibrary() {
  if(!libraryRows)search();
  libraryReset("真题","","普高");
  location.hash="library";
  search();
}

function librarySetup() {
  libraryIndex();
  const quick=document.createElement("div"),filters=document.createElement("div");
  quick.className=filters.className="line";
  quick.id="libQuick";
  filters.id="libFilters";
  $("total").before(quick,filters);
  $("total").setAttribute("aria-live","polite");
  function button(text,callback) {
    const btn=document.createElement("button");
    btn.type="button";btn.className="light";btn.textContent=text;
    btn.onclick=callback;quick.append(btn);return btn;
  }
  for(const [text,kind,stage] of [["课程","课程合集"],["教材","教材合集"],
    ["中考","考卷合集","初中"],["高考","考卷合集","普高"],["清空筛选","全部"]]){
    button(text,()=>{libraryReset(kind,stage);search();});
  }
  const retry=button("重新加载试卷",()=>{libraryLoadPapers();search();});
  retry.id="libRetry";retry.hidden=true;
  const refresh=()=>{shown=25;search();};
  function select(id,title,choices) {
    const label=document.createElement("label"),field=document.createElement("select");
    field.id=id;label.append(title,field);filters.append(label);
    options(id,[["","全部"],...choices]);field.onchange=refresh;
  }
  const pairs=items=>items.map(v=>[v,v]);
  const kinds=new Set(["全部",...Object.keys(libraryKinds),...libraryRows.map(x=>x.r.kind),"试卷目录"]);
  options("kind",pairs([...kinds]),val("kind")||"全部");
  select("libStage","学段",[["小学","小学"],["初中","初中"],["普高","高中"]]);
  select("libCode","学科",CK.subjects.map(s=>[s.code,s.name]));
  const years=new Set([...libraryRows.map(x=>x.r.year),...Array.from({length:10},(_,i)=>String(2017+i))]);
  select("libYear","年份",pairs([...years].filter(y=>/^\d{4}$/.test(y)).sort().reverse()));
  select("libRegion","省区",[["全国","全国及全国卷"],...pairs(libraryProvinces)]);
  select("libAnswers","答案与解析",[["any","有答案或解析"],["analysis","有解析入口"]]);
  $("search").oninput=$("kind").onchange=refresh;
  $("more").onclick=()=>{shown+=25;search();};
  libraryLoadPapers();
}

function libraryRender({r,answers,analysis,bound}) {
  const meta=[r.kind,r.stage,r.subject,r.year,r.region].filter(Boolean).join("　");
  const p=item("resources","\n"+[meta,r.provider,r.metric,r.note,r.rights].filter(Boolean).join("\n"));
  function link(label,url,first=false) {
    if(!libraryUrl(url))return;
    const a=document.createElement("a");
    a.href=url;a.textContent=label;a.rel="noopener noreferrer";a.target="_blank";
    if(first)p.prepend(a);
    else p.append("　",a);
  }
  link(r.title+" ↗",r.url,true);
  if(r.basis||answers.length||analysis||bound||r.answerIndex||r.question_pages)p.append("\n");
  if(analysis)link(answers.includes(r.analysis)?"答案与解析":"查看解析",r.analysis);
  answers.forEach((url,i)=>{
    if(url!==r.analysis)link((url===r.url?"原页含答案入口":"参考答案")+(answers.length>1?" "+(i+1):""),url);
  });
  if(bound)p.append("答案在合订本中");
  if(r.answerIndex)link("答案目录（待核对）",r.answerIndex);
  if(r.basis!==r.url)link("核对发布页",r.basis);
  if(!r.question_pages||!r.url.endsWith(".pdf"))return;
  for(const [code,range] of Object.entries(r.question_pages)) {
    if(!Array.isArray(range)||!range.every(Number.isInteger))continue;
    const mixed=r.mixed_pages||[];
    let start=range[0];
    while(start<=range[1]&&mixed.includes(start))start++;
    if(start>range[1])continue;
    let label=(CK.subjects.find(s=>s.code===code)?.name||code)+" 第 "+range.join("–")+" 页";
    if(mixed.some(i=>i>=range[0]&&i<=range[1]))label+="（含混排，跳至第 "+start+" 页）";
    link(label,r.url+"#page="+start);
  }
}

function search() {
  if(!libraryRows)librarySetup();
  const words=val("search").trim().toLowerCase().split(/\s+/).filter(Boolean);
  const kind=val("kind"),stage=val("libStage"),code=val("libCode"),year=val("libYear");
  const region=val("libRegion"),answer=val("libAnswers");
  const kinds=libraryKinds[kind]||[kind];
  const hits=libraryRows.filter(({r,codes,regions,answers,analysis,bound,searchable})=>
    (kind==="全部"||kinds.includes(r.kind)) &&
    (!stage||r.stage===stage||r.stage==="多学段"||
      (r.stage==="义务教育"&&(stage==="小学"||stage==="初中"))) &&
    (!code||codes.has(code)) && (!year||r.year===year) &&
    (!region||regions.includes(region)) &&
    (!answer||analysis||(answer==="any"&&(answers.length||bound))) &&
    words.every(w=>searchable.includes(w))
  );
  const message=libraryLoading?"　正在加载历年试卷…":$("libRetry").hidden?"":"　试卷索引加载失败，请重试。";
  $("total").textContent=hits.length+" 条资料，当前显示 "+Math.min(hits.length,shown)+" 条"+message;
  $("resources").replaceChildren();
  for(const row of hits.slice(0,shown))libraryRender(row);
  $("more").hidden=shown>=hits.length;
}
