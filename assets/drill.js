"use strict";
(()=>{
  const levels=["基础","进阶","挑战"], keys=["dKind","dStage","dCode","dYear","dPack","dTopic","dTier","dRate"];
  const pool=[], sources=new Map(CK.sources.map(s=>[s.id,s]));
  for(const q of CK.review){
    const src=sources.get(q.source);
    pool.push({id:q.source+"-"+q.no,kind:"review",stage:"初中",code:"math",year:+src.year,pack:q.source,
      name:src.year+" "+src.region+"中考",topic:q.topic,tier:q.tier,num:q.no,local:q});
  }
  for(const p of CK.packs)for(const [i,topic,tier,year,grade] of p.rows){
    pool.push({id:p.id+"-"+i,kind:p.kind==="练"?"practice":"exam",stage:p.stage,code:p.code,
      year:year||p.year||grade,pack:p.id,name:p.title,topic,tier,num:i+1,remote:p});
  }
  const byId=new Map(pool.map(q=>[q.id,q])), years=new Map(), family=new Map();
  const familyKey=q=>[q.kind,q.stage,q.code,q.topic].join("/");
  for(const q of pool){
    if(!family.has(familyKey(q)))family.set(familyKey(q),[]);
    family.get(familyKey(q)).push(q);
    for(const tag of [q.code,familyKey(q)]){
      const key=q.kind+tag;
      if(!years.has(key))years.set(key,new Set());
      years.get(key).add(q.year);
    }
  }
  const freq=q=>years.get(q.kind+familyKey(q)).size, available=q=>years.get(q.kind+q.code).size;
  const known=q=>q.kind!=="practice"&&!q.topic.includes("待分");
  const fields=[q=>q.kind,q=>q.stage,q=>q.code,q=>String(q.year),q=>q.pack,q=>q.topic,q=>String(q.tier),q=>known(q)?String(freq(q)):""];
  const name=code=>CK.subjects.find(s=>s.code===code)?.name||code;
  const text=(id,s)=>$(id).textContent=s;
  const number=q=>(q.local?"第 "+q.num+" 题":"整理序号 "+q.num);
  let selected,visible,content,variant,cache,loading,submitted=false,step=0;
  function filter(from=0,focus=null){
    let result=pool;
    if(focus)$("dKind").value=focus.kind;
    keys.forEach((id,i)=>{
      const field=fields[i];
      if(i>from||focus&&i>0){
        let map=new Map();
        for(const q of result){
          const v=field(q);
          if(v&&!map.has(v))map.set(v,[v,q.stage==="普高"?"高中":v,name(v),q.kind==="practice"?v+" 年级":v,q.name,v,levels[v],v+" 年出现"][i]);
        }
        let list=[...map.entries()];
        if([3,6,7].includes(i))list.sort((a,b)=>i===6?a[0]-b[0]:b[0]-a[0]);
        if(i>2)list.unshift(["","全部"]);
        const choice=focus?(i<=2?field(focus):""):i===2?"math":"";
        options(id,list,choice);$(id).disabled=list.length<2;
      }
      const v=val(id);
      if(v)result=result.filter(q=>field(q)===v);
    });
    visible=result.sort((a,b)=>b.year-a.year);
    if(!visible.length)throw Error("没有可选题目");
    select(focus||visible[0]);
  }
  function select(q){
    const index=visible.indexOf(q),start=Math.max(0,index-80),to=Math.min(visible.length,start+180);
    const items=visible.slice(start,to).map((x,i)=>[x.id,(start+i+1)+"/"+visible.length+" · "+x.name+" · "+number(x)+" · "+x.topic]);
    if(start)items.unshift(["previous","↑ 前一组"]);
    if(to<visible.length)items.push(["following","↓ 后一组"]);
    options("dItem",items,q.id);
    if(loading){loading.abort();loading=null;}
    selected=q;content=null;submitted=false;$("dAnswer").value="";
    document.dispatchEvent(new Event("ck12drillchange"));
    $("dWork").hidden=true;$("dLoad").hidden=true;$("dAI").disabled=true;
    $("dSource").hidden=true;$("dAdultLine").hidden=q.stage!=="小学";$("dAdult").checked=false;
    text("dStatus","");$("dFile").value="";$("dFetch").disabled=false;
    const group=family.get(familyKey(q));
    const indexInGroup=group.indexOf(q);
    const others=[...group.slice(indexInGroup+1),...group.slice(0,indexInGroup)].filter(x=>x!==q&&!x.topic.includes("待分"));
    variant=others[0];
    $("dSwitch").disabled=!variant;$("dNext").disabled=visible.length<2;
    text("dPair",variant?"可换练同标签的另 "+others.length+" 题。换练会重设年份、卷别和难度筛选。":"暂无同标签题，可让 AI 举一个新例子。");
    text("dLabel",[q.name,number(q),q.topic,levels[q.tier]+" · 估计"].join("　/　"));
    text("dFreq",known(q)?freq(q)+" / "+available(q)+" 个样本年":q.kind==="practice"?"专项练习":"未归类");
    text("dMeta",known(q)?"当前同类同科样本中，按知识点标签统计出现过的年份，共 "+group.length+" 条。统计不随筛选变化，不代表全国命题概率。":"这里不统计考频。请对照实际题意核实标签。");
    if(q.local){
      show({...q.local,text:q.local.prompt});
    }else{
      $("dRaw").href=q.remote.url;
      if(cache?.sha===q.remote.sha)show(parse(q,cache.data));
      else if(location.hostname==="127.0.0.1")setTimeout(()=>{if(selected===q&&!loading&&!content)load(null,true);},40);
      else $("dLoad").hidden=false;
    }
  }
  function parse(q,data){
    if(q.remote.kind!=="卷")return data.questions[q.num-1];
    const fragment=data[q.num];
    const [prompt,opts]=fragment.split("\\end{problem}")[0].split("\\choices");
    const values=Array.from(opts.matchAll(/^\s*\{(.*)\}\s*$/gm),m=>m[1]);
    const answer=fragment.match(/\\begin\{answer\}\s*([ABCD]{1,4})\s*\\end\{answer\}/)[1];
    return {text:prompt.trim(),options:Object.fromEntries(values.map((v,i)=>["ABCD"[i],v])),answer,
      questionType:answer.length>1?"multiple_choice":"single_choice",
      analysis:fragment.match(/\\begin\{solution\}([\s\S]+?)\\end\{solution\}/)[1].trim()};
  }
  async function load(file,local=false){
    const q=selected,p=q.remote;
    if(!p)return;
    loading?.abort();
    const call=loading=new AbortController(),timer=setTimeout(()=>call.abort(),25000);
    $("dFetch").disabled=true;text("dStatus","正在检查题包版本…");
    try{
      let input=file;
      if(!input){
        input=await fetch(local?"/packs/"+p.sha+".pack":p.url,{credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",signal:call.signal});
        if(!input.ok)throw Error();
      }
      if(input.size>6000000)throw Error();
      const bytes=await input.arrayBuffer();
      if(bytes.byteLength>6000000)throw Error();
      const source=new TextDecoder("utf-8",{ignoreBOM:true,fatal:true}).decode(bytes).replace(/\r\n/g,"\n");
      const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(source));
      if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")!==p.sha)throw Error();
      if(call!==loading||q!==selected)return;
      const data=p.kind==="卷"?source.split("\\begin{problem}"):JSON.parse(source.replace(/^\uFEFF/,""));
      cache={sha:p.sha,data};show(parse(q,data));
    }catch{
      if(call!==loading||q!==selected)return;
      $("dLoad").hidden=false;
      text("dStatus",local?"本机未找到匹配的题包。可手动选择文件或自愿联网读取。":"无法读取或版本不匹配。请核对网络和原始文件，或改做内置中考题。");
    }finally{
      clearTimeout(timer);if(call===loading){loading=null;$("dFetch").disabled=false;}
    }
  }
  function math(parent,value){
    const raw=String(value).replace(/\\quad\b/g,"　");
    parent.replaceChildren();
    const rx=/\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$\$([^$]+)\$\$|\$([^$\n]+)\$/g;
    let pos=0;
    for(const m of raw.matchAll(rx)){
      const span=document.createElement("span");
      parent.append(raw.slice(pos,m.index),span);pos=m.index+m[0].length;
      try{
        katex.render(m[1]||m[2]||m[3]||m[4],span,{trust:false,output:"mathml",strict:"ignore",maxExpand:150,maxSize:10,
          macros:{"\\i":"\\mathrm{i}","\\bs":"\\boldsymbol"}});
      }catch{span.textContent=m[0];}
    }
    parent.append(raw.slice(pos));
  }
  function show(value){
    content=value;submitted=false;step=0;
    $("dWork").hidden=false;$("dLoad").hidden=true;$("dAI").disabled=false;
    $("dFeedback").hidden=true;$("dSolution").open=false;$("dSource").hidden=true;
    $("dAnswer").value="";$("dCause").selectedIndex=0;$("dSave").disabled=false;
    text("dResult","");text("dKey","");text("dAnalysis","");
    text("dStatus",selected.local?"据官方试卷重编 · 自编解析":(value.source||selected.name)+" · 第三方整理，请核对原卷");
    math($("dStem"),value.text);
    $("dOptions").replaceChildren();
    for(const [key,option] of Object.entries(value.options||{})){
      const b=document.createElement("button");b.className="light mathText";math(b,key+"　"+option);
      b.onclick=()=>{
        if(submitted)return;
        const a=$("dAnswer");
        a.value=value.questionType==="multiple_choice"?(a.value.includes(key)?a.value.replace(key,""):[...a.value,key].sort().join("")):key;
      };
      $("dOptions").append(b);
    }
    $("dAnswer").readOnly=false;$("dHint").disabled=$("dCheck").disabled=false;
  }
  const hints={读题:"圈出限制词，把问题改写成自己的一句话。",概念:"说出这个概念成立的必要条件，找一个不满足它的反例。",方法:"从目标倒推一步，列出还缺的依据。",运算:"逐行核对符号和单位，用估算或代入回查。",表达:"补一句连接理由，说明前一条依据怎样得到下一步。",待核对:"先找自己与解析第一次不同的位置。只有一次记录，暂不判断原因。"};
  function grade(){
    const attempt=val("dAnswer").trim().normalize("NFKC").toUpperCase().replace(/−/g,"-");
    if(!attempt){text("dResult","先试着写一个答案或第一步。");return;}
    const key=String(content.answer).trim();
    const choice=/^[A-D]$/.test(key)&&content.questionType==="single_choice";
    const multiple=/^[A-D]{2,4}$/.test(key)&&content.questionType==="multiple_choice";
    const numeric=selected.local&&/^-?\d+(\.\d+)?$/.test(key)&&/^-?\d+(\.\d+)?$/.test(attempt)&&attempt.length<=12;
    const letters=attempt.replace(/[ ,、]/g,"");
    const correct=numeric?Number(attempt)===Number(key):choice&&/^[A-D]$/.test(letters)?letters===key:
      multiple&&/^[A-D]{1,4}$/.test(letters)?[...letters].sort().join("")===[...key].sort().join(""):attempt===key?true:null;
    text("dResult",correct===null?"请自评。核对等价写法、过程与结论。":correct?(step?"提示后与参考答案一致。":"与参考答案一致。")+" 能说出关键依据吗？":"和参考答案不同。对照解析，找出第一处分歧。");
    $("dFeedback").hidden=false;$("dAnswer").readOnly=true;$("dHint").disabled=$("dCheck").disabled=true;submitted=true;
    math($("dKey"),key);math($("dAnalysis"),content.analysis);
    text("dAdvice",hints[val("dCause")]);
    if(selected.local){
      const src=sources.get(selected.pack);$("dSource").hidden=false;
      $("dSource").href=src.url+"#page="+selected.local.page;
      text("dSource","官方 PDF 第 "+selected.local.page+" 页"+(src.mixed_pages?.includes(selected.local.page)?" · 混排其他科答案":""));
    }
  }
  function log(){
    $("drillLog").replaceChildren();
    for(const e of [...(state.drill||[])].reverse()){
      const q=byId.get(e.id);if(!q)continue;
      const box=item("drillLog",[q.name,number(q),q.topic,e.cause,"复测 "+e.review].join("　")+"\n"+hints[e.cause]+"\n");
      for(const label of ["重新做题","移出错题本"]){
        const b=document.createElement("button");b.textContent=label;
        b.onclick=()=>{if(label==="重新做题"){filter(0,q);location.hash="drill";}
          else{state.drill=state.drill.filter(x=>x.id!==e.id);remember();renderLog();}};
        box.append(b);
      }
    }
  }
  keys.forEach((key,i)=>$(key).onchange=()=>filter(i));
  $("dItem").onchange=()=>{
    const v=val("dItem"),list=$("dItem").options;
    select(byId.get(v)||visible[visible.indexOf(byId.get(list[v==="previous"?1:list.length-2].value))+(v==="previous"?-1:1)]);
  };
  $("dNext").onclick=()=>select(visible[(visible.indexOf(selected)+1)%visible.length]);
  $("dSwitch").onclick=()=>filter(0,variant);
  $("dFetch").onclick=()=>load();$("dFile").onchange=()=>{if($("dFile").files.length)load($("dFile").files[0]);};
  $("dHint").onclick=()=>text("dResult",++step===1?(content.hint||"围绕「"+selected.topic+"」，先找一个题中明确给出的条件。"):"把已知和所求分成两列，找一条能把它们联系起来的依据。");
  $("dCheck").onclick=grade;$("dRetry").onclick=()=>show(content);
  $("dCause").onchange=()=>text("dAdvice",hints[val("dCause")]);
  $("dSave").onclick=()=>{
    state.drill=(state.drill||[]).filter(x=>x.id!==selected.id);state.drill.push({id:selected.id,cause:val("dCause"),review:day(1)});
    remember();$("dSave").disabled=true;text("dResult","已收入错题本。明天遮住参考解再试一次。");
  };
  $("dAI").onclick=()=>$("aiOpen").click();
  function context(){
    if(!selected||location.hash!=="#drill"||!content)return null;
    const q=selected,nodes=CK.graph.filter(n=>n.stage===q.stage&&n.subject===q.code);
    const n=nodes.find(n=>n.title.includes(q.topic))||nodes[0];
    if(!n)return null;
    return {id:q.id,node:{...n,title:q.topic},adult:$("dAdult").checked,
      body:"知识点　"+q.topic+(q.local?"\n题目　"+content.text:"\n请让我用自己的话补充题意。")+
        "\n我试过　"+val("dAnswer")+(submitted?"\n我想核对　"+val("dCause"):"")};
  }
  window.CKDrill={context,log};filter();if(location.hash==="#log")log();
})();
