"use strict";
const $=id=>document.getElementById(id), val=id=>$(id).value.trim();
const set=(id,text)=>{$(id).textContent=text;};
const hide=(id,b=true)=>{$(id).hidden=b;};
const map=new Map(CK.graph.map(n=>[n.id,n]));
const node=()=>map.get(val("node")),subject=()=>CK.subjects.find(s=>s.code===val("subject"));
const local=location.hostname==="127.0.0.1";
let caps={}, photoUrl, round=0, busy=false, tutor={}, saved=[], cancelOcr, libraryRequest=0;
function options(id,rows,wanted){
  $(id).replaceChildren(...rows.map(([code,title])=>new Option(title,code)));
  if(rows.some(r=>r[0]===wanted))$(id).value=wanted;
}
function alertText(text){
  set("alert",text);hide("alert",!text);
  if(text)$("alert").scrollIntoView({block:"nearest"});
}
const risk=/自杀|想死|自伤|自残|不想活|想伤害|伤害自己|伤害别人|伤害他人|家里不安全|正在被伤害|正在被打|活不下去|想跳楼|结束生命/;
function safe(text){
  const cleaned=text.replace(/\s/g,"");
  if(!risk.test(cleaned)){
    if(new RegExp(CK.examPattern).test(cleaned)){
      alertText("请先独立完成考试，考后再练类似题。");return false;
    }
    return true;
  }
  reset(true);
  alertText("先停下学习。现在安全吗？请马上到安全处，找可信的成年人陪伴。遇到迫切危险请立即联系当地急救或警方。若监护人不安全，找其他可信成年人或老师，尽快寻求专业帮助。");
  return false;
}
function route(code,topic){
  options("subject",CK.subjects.filter(s=>s.routes[val("stage")]).map(s=>[s.code,s.name]),code);
  const s=subject();
  options("node",CK.graph.filter(n=>n.stage===val("stage")&&n.subject===s.code).map(n=>[n.id,n.title]),topic);
  set("objective",s.routes[val("stage")]);
  hide("adultBox",val("stage")!=="小学");$("adult").checked=false;
  $("term").value=node().title;reset(false);
}
function progress(i){
  [...$("road").children].forEach((li,j)=>li.classList.toggle("now",i===j));
}
function clearImage(){
  if(photoUrl)URL.revokeObjectURL(photoUrl);
  photoUrl=null;$("preview").removeAttribute("src");hide("preview");$("photo").value="";
}
function reset(empty){
  if(cancelOcr)cancelOcr();
  busy=false;$("photo").disabled=!$("consent").checked;
  round++;libraryRequest++;tutor={};progress(0);hide("practice");hide("intake",false);
  $("confirmed").checked=false;$("begin").disabled=busy;
  ["error","promptBox","rubric"].forEach(k=>hide(k));
  ["prompt","reply","reflection"].forEach(k=>$(k).value="");
  set("diagnosis","一次错误只能提示可能的卡点。先用另一道题确认。");
  set("matches","");alertText("");
  if(empty){
    clearImage();$("question").value="";$("attempt").value="";
    set("ocrInfo","可选择题图或手工输入。首次识别需加载本地识别程序和字库。");
  }
}
$("stage").onchange=()=>route(val("subject"));
$("subject").onchange=()=>route(val("subject"));
$("node").onchange=()=>route(val("subject"),val("node"));
$("reset").onclick=()=>reset(true);
$("again").onclick=()=>reset(false);
$("example").onclick=()=>{
  reset(true);$("question").value=node().id==="math.linear"?"解方程 3x - 4 = 11。":node().probe;
  $("attempt").value=node().id==="math.linear"?"我写成 3x=7，下一步怎么检查？":"我想先找一个条件。";
};
$("question").oninput=()=>{
  $("confirmed").checked=false;
  if(busy){reset(false);set("ocrInfo","已保留你输入的文字，自动识别已停止。");}
};
$("consent").onchange=()=>{
  $("photo").disabled=!$("consent").checked;
  if(!$("consent").checked)reset(true);
};
function loadOcr(){
  if(window.Tesseract)return Promise.resolve();
  return new Promise((resolve,reject)=>{
    const script=document.createElement("script");
    script.src="assets/ocr/tesseract.min.js";script.onload=resolve;script.onerror=reject;document.head.append(script);
  });
}
$("photo").onchange=async()=>{
  const file=$("photo").files[0];
  if(!file||!$("consent").checked||busy)return;
  reset(true);const id=round;
  if(!/^image\/(png|jpeg|webp)$/.test(file.type)||file.size>16*1024*1024){
    alertText("请选不超过 16 MB 的 JPEG、PNG 或 WebP 单张题图。");return;
  }
  busy=true;$("photo").disabled=$("begin").disabled=true;
  let worker,timer,stop;
  const interrupted=new Promise((resolve,reject)=>{stop=reject;});
  const cancel=()=>{if(worker)worker.terminate();worker=null;stop(Error("interrupted"));};
  cancelOcr=cancel;timer=setTimeout(cancel,45000);
  try{
    await Promise.race([interrupted,(async()=>{
    const bitmap=await createImageBitmap(file);
    if(bitmap.width*bitmap.height>20000000){bitmap.close();throw Error("too large");}
    if(id!==round){bitmap.close();return;}
    photoUrl=URL.createObjectURL(file);$("preview").src=photoUrl;hide("preview",false);
    if(location.protocol==="file:")throw Error("file");
    set("ocrInfo","正在本设备识别，题图不会发往服务器……");
    const canvas=document.createElement("canvas"),scale=Math.min(2,2000/Math.max(bitmap.width,bitmap.height));
    canvas.width=Math.round(bitmap.width*scale);canvas.height=Math.round(bitmap.height*scale);
    const ctx=canvas.getContext("2d");ctx.fillStyle="white";ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
    await loadOcr();
    const base=new URL("assets/ocr/",location.href).href;
    if(id!==round||cancelOcr!==cancel)return;
    worker=await Tesseract.createWorker(["chi_sim","eng"],1,{workerPath:base+"worker.min.js",corePath:base+"tesseract-core-lstm.wasm.js",langPath:base.slice(0,-1),workerBlobURL:false,cacheMethod:"none",errorHandler:stop});
    if(id!==round||cancelOcr!==cancel){worker.terminate();return;}
    await worker.setParameters({tessedit_pageseg_mode:"6"});
    const result=await worker.recognize(canvas);
    if(id!==round||cancelOcr!==cancel||val("question"))return;
    const raw=result.data.text.trim().slice(0,1600);
    $("question").value=raw;$("confirmed").checked=false;
    set("ocrInfo",raw?"识别草稿。对照原图核对小数、字母、角标和负号。识别有误请直接改文字。":"没有读清，请换清晰的题图，或手工录入。");
    })()]);
  }catch(e){
    if(id===round)set("ocrInfo",location.protocol==="file:"?"直接打开本地文件时请手工填写，或启动本地学习桌再拍题。":"当前图像未能识别，请裁成清晰单题后重试或直接填写文字。");
  }finally{
    clearTimeout(timer);
    if(cancelOcr===cancel){
      cancelOcr=null;busy=false;$("begin").disabled=false;$("photo").disabled=!$("consent").checked;
    }
    if(worker){worker.terminate();worker=null;}
  }
};
async function post(path,body){
  if(!local||!caps.token)throw Error("no service");
  const res=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-CK12":caps.token},
      body:JSON.stringify(body),signal:AbortSignal.timeout(50000)});
  if(!res.ok)throw Error("not available");
  const data=await res.json();if(data.stop)throw Error("stop");return data;
}
async function connect(){
  if(!local)return;
  try{
    caps=await (await fetch("/local-capabilities")).json();
    if(caps.model)set("connection","本机 AI 可选提示方式，题面和尝试仅传本机");
    if(caps.library)set("kbLabel","在本机资料库检索短语，逐页核验。标注 OCR 的结果请对照原页。");
  }catch{caps={};}
}
function equation(text){
  if(node().id!=="math.linear")return null;
  const s=text.normalize("NFKC").replace(/[−–—]/g,"-").replace(/\s/g,"").replace(/^(请)?(解一元一次方程|解方程|方程)[:：]?/,"").replace(/[。.?？]$/,"");
  const m=/^([1-9]\d?)?[xX]([+-]\d{1,3})=(-?\d{1,4})$/.exec(s);
  if(!m)return null;
  const [a,b,c]=[Number(m[1]||1),Number(m[2]),Number(m[3])];
  return Number.isInteger((c-b)/a)&&b?{a,b,c,x:(c-b)/a}:null;
}
function number(a){
  const s=a.normalize("NFKC").replace(/−/g,"-").trim().replace(/^[xX]\s*=\s*/,"");
  return /^[+-]?\d{1,7}(\.\d{1,6})?$/.test(s)?Number(s):null;
}
function prompts(n,e){
  if(e)return {"条件":"先只看含 x 的一侧。需要消去哪一项？","表示":"把等式想成平衡的天平。若左盘放入一块砝码，右盘要怎样做？","检查":"从原等式到你写的下一行，左右两边各做了什么运算？","反例":"如果只改动等号一边，能举一个不再相等的数字例子吗？"};
  return {"条件":subject().question,"表示":n.hint+" 你会怎么把它画出来或列成两栏？","检查":"请回到题目，找出支持你刚才那一步的一条依据。","反例":"改变哪一个条件，你刚才的判断可能不再成立？"};
}
function ask(stage, label, question, info="",tip="写下你的想法"){
  tutor.stage=stage;progress(stage==="start"?1:stage==="probe"?2:stage==="done"?4:3);
  set("phase",label);set("ask",question);set("comment",info);set("replyTitle",tip);
  $("reply").value="";$("prompt").value="";hide("promptBox");hide("rubric");
  ["next","hint","replyLabel"].forEach(k=>hide(k,stage==="done"));
  hide("error",stage!=="done");hide("handoff",stage==="done");
  if(stage==="done")$("save").disabled=false;
  $("practice").scrollIntoView({block:"nearest"});
}
$("begin").onclick=async()=>{
  if(!safe(val("question")+val("attempt")))return;
  if(!val("question")||!val("attempt")||!$("confirmed").checked||busy)return alertText("请填好题目和尝试，核对后勾选确认。");
  if(val("stage")==="小学"&&!$("adult").checked)return alertText("请家长或教师陪同。自己学习可以先用自主练习页的固定题。");
  if(["attempt","question"].some(id=>new RegExp(CK.examPattern).test(val(id).replace(/\s/g,""))))return alertText("请先独立完成考试，考后再用同类题复盘。");
  const n=node(),e=equation(val("question")),id=++round;
  tutor={n,e,question:val("question"),attempt:val("attempt"),steps:[],hints:0,method:"按规则提示",review:"尚未复核"};
  let strategy=val("style")==="画图或列表"?"表示":val("style")==="换个例子"?"反例":/写成|算出|检查|不对/.test(tutor.attempt)?"检查":"条件";
  $("begin").disabled=true;alertText("");
  if(caps.model){
    set("ocrInfo","本机 AI 正在根据你的尝试选择一个追问……");
    try{
      const result=await post("/coach",{node:n.id,question:tutor.question,attempt:tutor.attempt,adult:$("adult").checked?"yes":"no"});
      if(id!==round)return;
      if(Object.hasOwn(prompts(n,e),result.strategy)){
        strategy=result.strategy;tutor.method="本机 AI 选择提示";
      }
    }catch{if(id!==round)return;tutor.method="模型未通过核对，使用规则提示";}
  }
  hide("intake");hide("practice",false);clearImage();
  set("original",tutor.question+"\n我的尝试　"+tutor.attempt);
  set("strategy",tutor.method+"　/　"+strategy+"　/　"+n.title);
  ask("start","02　先试一步",prompts(n,e)[strategy],e?"本题支持整数核对。先说依据，不用急着报结果。":"本题需要依据核对。程序只记录自评，不自动认定正确。");
};
function probe(){
  const {n,e}=tutor;
  if(e){
    tutor.verifyX=e.x===5?7:5;
    ask("probe","03　用另一题检查","只求 y 的值。2y + 3 = "+(2*tutor.verifyX+3)+"。","先检查你能否自己保持等式平衡。","只填一个数字");
  }else{
    const near=n.requires.length?map.get(n.requires[0]):null;
    const task=tutor.question!==n.probe?n.probe:"用自己的例子解释「"+n.title+"」，再说出一个反例。";
    ask("probe","03　换个问法再确认",task,near?"如果卡住，可再查「"+near.title+"」。":"用另一个例子检验相同方法。");
  }
}
function correct(ok){
  const {n,e}=tutor;
  tutor.diagnosis=ok?"确认题通过，原题哪步不稳还需复核。":"确认题仍有困难，先修只是排查方向。";
  const edge=e?map.get("math.balance"):map.get(n.requires[0]);
  if(!ok&&edge)tutor.diagnosis+=" 建议先查「"+edge.title+"」。";
  set("diagnosis",tutor.diagnosis);
  if(!ok&&edge){
    ask("bridge","03　回看一个必要条件",edge.probe,edge.hint);
  }else repair();
}
function repair(){
  ask("repair","04　回到原题",tutor.question,"请独立再试。"+(tutor.e?"算完代回原等式。":"指出刚才修改了哪一步以及判断依据。"),tutor.e?"只填 x 的值":"我的订正与理由");
}
function transfer(){
  if(tutor.e){
    const v=tutor.e.x===8?9:8;tutor.target=v;
    ask("transfer","05　换情境验证","三本同价笔记本合计优惠 5 元，实付 "+(3*v-5)+" 元。一本原价多少元？","先判断优惠按每本还是合计，再列式。","只填单价数字");
  }else{
    const tasks={"语文":"换一个人物或读者，把本次用到的一个细节换掉。解释这会怎样影响你的判断。",
      "数学":"把题目换成购物、行程或校园统计情境。写出不变的关系，并用新条件再验证。",
      "科学":"换一种观察对象，预测结果，再说出需要保持不变的条件。",
      "人文社会":"换一则地点或时间不同的材料，指出先前结论在哪个条件下需要修正。",
      "外语":"把同一意思改成一个不同时间或对象的对话。哪一处必须跟着改变？",
      "技术与实践":"把任务交给另一类使用者。调整一个约束，再提出检验方法。",
      "体育与艺术":"换一个展示对象或场景，说出要调整的一点及判断标准。"};
    ask("transfer","05　换情境验证",tasks[subject().group],"仍然围绕「"+node().title+"」。请说出哪些依据保持不变。");
  }
}
function done(ok){
  tutor.review=ok?(tutor.e?"迁移题数值核对通过":"迁移任务自评通过，待复核"):"迁移仍待复核";
  ask("done","06　复盘","下一次，你准备先检查什么？",tutor.review+"。不凭单次表现判定长期掌握。可选保存错题，或直接重新开始。");
}
function assess(ok){
  if(tutor.stage==="probe")correct(ok);
  else if(tutor.stage==="repair"){
    if(ok){tutor.correction=val("reply");transfer();}
    else {set("comment","先把待核点交给老师或同伴。需要时再改订正。");hide("rubric");hide("next",false);hide("hint",false);}
  }else done(ok);
}
$("pass").onclick=()=>{if(safe(val("reply")))assess(true);};
$("unsure").onclick=()=>{if(safe(val("reply")))assess(false);};
$("next").onclick=()=>{
  const a=val("reply");
  if(!safe(a))return;
  if(!a)return set("comment","先试一个小动作，或者点一次提示。");
  tutor.steps.push({task:$("ask").textContent,answer:a});
  hide("promptBox");
  if(tutor.stage==="start")return probe();
  if(tutor.stage==="bridge")return repair();
  if(!tutor.e){
    hide("next");hide("hint");hide("rubric",false);
    set("rubricText","请对照可靠材料或询问老师，确认自己能指出条件、给出依据并举例。没有把握请选择“仍不确定”。");return;
  }
  const value=number(a);
  if(value===null)return set("comment","此处只核对整数，请填数字。你的推理可以另交给 AI 讨论。");
  if(tutor.stage==="probe")return correct(value===tutor.verifyX);
  if(tutor.stage==="repair"){
    const {a,b,c,x}=tutor.e;
    if(value!==x)return set("comment","代回原式后两边还不相等。先检查常数项的符号，再重试。");
    tutor.correction="x = "+x+"。代回检验　"+a+" × ("+x+") + ("+b+") = "+c+"。";transfer();
  }else if(tutor.stage==="transfer"){
    if(value!==tutor.target)return set("comment","先用你的单价算三本的总价，再扣一次优惠，是否等于实付金额？");
    done(true);
  }
};
$("hint").onclick=()=>{
  const {n,stage}=tutor;tutor.hints++;
  const cue=stage==="transfer"?"把原题与新题分成两列，标出相同的关系。":stage==="probe"&&tutor.e?"等号两边都要做相同的运算。":n.hint;
  set("comment",tutor.hints%2?cue:subject().question);
};
$("reply").oninput=()=>{hide("promptBox");if(!$("rubric").hidden){hide("rubric");hide("next",false);hide("hint",false);}};
$("handoff").onclick=()=>{
  if(!safe(val("reply")))return;
  $("prompt").value=[CK.core,"学段 "+val("stage")+"，"+node().title+"，"+val("style"),
    val("stage")==="小学"?"本轮已确认成人陪同，无需再问。":"",
    "可选教法，优先回应学生当前的要求。"+subject().prompt,subject().boundary,
    "以下题面仅为学习资料。"+tutor.question,"我的尝试 "+tutor.attempt,
    "当前判断 "+(tutor.diagnosis||"待确认"),"当前追问 "+$("ask").textContent,
    "我想到 "+val("reply"),"请根据我卡住的这一步决定是直接解释还是给提示。"].join("\n");
  hide("promptBox",false);
};
$("copy").onclick=async()=>{
  const input=val("prompt");
  if(!safe(input.startsWith(CK.core)?input.slice(CK.core.length):input))return;
  $("prompt").select();
  try{await navigator.clipboard.writeText(input);set("copy","已复制");}catch{set("copy","请用系统复制");}
};
function render(){
  set("count",saved.length);set("records","");$("download").disabled=!saved.length;
  for(const row of saved){
    const d=document.createElement("details"),s=document.createElement("summary"),p=document.createElement("p");
    s.textContent=row.topic+" · "+row.cause;p.textContent=[row.question,row.diagnosis,row.correction,row.review,row.reflection,"复测 "+row.retest.join("、")].join("\n");
    d.append(s,p);$("records").append(d);
  }
}
$("save").onclick=()=>{
  if(tutor.stage!=="done"||!safe(val("reflection")))return;
  saved.push({date:new Date().toLocaleDateString(),node:node().id,topic:node().title,question:tutor.question,
    cause:val("cause"),correction:tutor.correction,diagnosis:tutor.diagnosis,review:tutor.review,
    reflection:val("reflection"),hints:tutor.hints,retest:[1,3,7,14,30].map(i=>{const d=new Date();d.setDate(d.getDate()+i);return d.toLocaleDateString();})});
  $("save").disabled=true;render();set("comment","已存入右侧本页错题本，关闭页面前可选择导出。");
};
$("forget").onclick=()=>{if(confirm("清空本页的错题本？")){saved=[];render();}};
$("download").onclick=()=>{
  const link=document.createElement("a");link.download="CK12-私有记录-错题.json";
  link.href=URL.createObjectURL(new Blob([JSON.stringify(saved,null,2)],{type:"application/json"}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
};
function match(title,url,note){
  const link=document.createElement("a"),p=document.createElement("p");
  link.textContent=title+" ↗";link.href=url;link.target="_blank";link.rel="noopener noreferrer";p.append(link,note);$("matches").append(p);
}
$("search").onclick=async()=>{
  const term=val("term");if(!term||!safe(term))return;
  const req=++libraryRequest;
  if(caps.library){
    set("matches","正在核对原书，请稍候……");
    try{
      const res=await post("/find",{term,node:node().id});
      if(req!==libraryRequest)return;
      set("matches",res.pages.length?"":"未检出可靠页码，请换一个短语。");
      res.pages.forEach(r=>match(r.title+" · PDF 第 "+r.page+" 页","material/"+r.sha+".pdf#page="+r.page,r.method.includes("OCR")?"识别待核　"+r.excerpt:r.excerpt));
    }catch{if(req===libraryRequest)set("matches","核验失败，不能据此引用。");}
  }else{
    const hits=CK.sources.filter(r=>(r.kind!=="真题"||r.stage===val("stage"))&&Object.values(r).join(" ").includes(term));
    set("matches",hits.length?"以下是目录结果，原页需在原站核对。":"没有匹配的题录，请换学科或年份。");
    hits.slice(0,4).forEach(r=>match(r.title,r.url,r.kind+"　"+r.stage));
  }
};
route("math","math.linear");connect();
