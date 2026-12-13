const $=id=>document.getElementById(id);
const app=document.body.dataset.app;
let project=null,token="",stream=null,busy=false,dirty=false,shareMode=false;
const storage="cineagent:"+app;
const statusBusy=["PLANNING","GENERATING","ASSEMBLING","EVALUATING"];
function error(e){$("error").textContent=e instanceof Error?e.message:String(e)}
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el}
async function api(path,method="GET",body,access){
  const r=await fetch("/api"+path,{method,headers:{"Content-Type":"application/json","X-Project-Token":token,...(access?{"X-Access-Key":access}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
  const data=await r.json();if(!r.ok)throw Error(typeof data.detail==="string"?data.detail:JSON.stringify(data.detail));return data;
}
function current(){return project?.versions[project.current-1]}
function filmURL(v,download=false){return "/api/projects/"+project.id+"/film?token="+encodeURIComponent(token)+"&v="+v+(download?"&download=true":"")}
function appendEvent(e){const row=node("li",e.type+" · "+e.detail);row.title=e.time;$("events").append(row);$("events").scrollTop=$("events").scrollHeight}
function render(p,force=false){
  const previous=project;
  if(previous?.id===p.id&&(previous.events.at(-1)?.seq||0)>(p.events.at(-1)?.seq||0))return;
  project=p;const v=current();const running=statusBusy.includes(p.state);
  $("state").textContent=p.state;$("title").textContent=v?.film.title||"创作准备";
  $("events").replaceChildren();p.events.forEach(appendEvent);
  $("film").hidden=!v;$("delivery").hidden=!v?.artifact;
  if($("revision"))$("revision").hidden=!v||running||shareMode;
  if(app==="homeecho"){
    $("recipient").textContent="致 · "+(p.request.recipient||"重要的人");
    $("message").textContent=p.request.message||"";
    $("sender").textContent="— "+(p.request.sender||"寄件人")+"\n"+(p.request.hometown||"");
  }
  const player=$("player");player.hidden=!v?.artifact;$("screen").querySelector(".empty").hidden=!!v?.artifact;
  if(v?.artifact){const url=filmURL(v.number);if(player.getAttribute("src")!==url)player.src=url;$("download").href=filmURL(v.number,true)}
  else if(player.hasAttribute("src")){player.removeAttribute("src");player.load()}
  if(!v)return;
  $("treatment").textContent=v.film.treatment;
  $("bibles").textContent=[v.film.brief,v.film.screenplay,v.film.character_bible,v.film.scene_bible,v.film.style_bible,v.film.continuity_bible,v.film.authenticity].join("\n\n");
  $("prompts").textContent=v.plan.provider+" / "+v.plan.model+"\n"+v.plan.segments.map(s=>s.duration+"s\n"+s.prompt).join("\n\n");
  $("quality").textContent=v.quality?JSON.stringify(v.quality,null,2):"尚未审片；不会生成虚假 SQS 分数。";
  $("budget").textContent="累计 "+p.calls_used+" / "+p.max_calls+" 次；当前计划最多 "+v.plan.calls+" 次调用（命中缓存时减少）。费用待提供方确认。";
  $("generate").disabled=running||shareMode||!["AWAITING_APPROVAL","APPROVED"].includes(p.state);
  $("resume").hidden=shareMode||!["RECONCILIATION_REQUIRED","CANCELLED"].includes(p.state);
  $("cancel").hidden=shareMode||!["GENERATING","ASSEMBLING","EVALUATING"].includes(p.state);
  $("save").disabled=running||shareMode||p.state==="RECONCILIATION_REQUIRED";
  if($("revise"))$("revise").disabled=$("save").disabled;
  if(force||!previous||previous.id!==p.id||previous.current!==p.current||statusBusy.includes(previous.state)!==running){
    $("shots").replaceChildren();$("timeline").replaceChildren();
    for(const s of v.film.shots){
      const clip=node("button",s.id+" / "+(s.end-s.start)+"s","clip");clip.style.flex=String(s.end-s.start);clip.onclick=()=>document.getElementById("shot-"+s.id).scrollIntoView({behavior:"smooth"});$("timeline").append(clip);
      const row=node("article",undefined,"shot");row.id="shot-"+s.id;row.dataset.id=s.id;
      const head=node("div",undefined,"shot-head");
      const select=node("label");const checkbox=node("input");checkbox.type="checkbox";checkbox.className="shot-select";checkbox.disabled=shareMode;select.append(checkbox,document.createTextNode(s.id+" · "+s.start+"–"+s.end+"s"));head.append(select,node("small",s.purpose));row.append(head);
      for(const [field,label] of [["scene","场景"],["action","动作"],["framing","景别"],["movement","运镜"],["lighting","灯光"]]){
        const l=node("label",label),t=node("textarea");t.dataset.field=field;t.value=s[field];t.disabled=shareMode||running;t.oninput=()=>{dirty=true};l.append(t);row.append(l);
      }
      const details=node("details");details.append(node("summary","完整镜头参数"),node("pre",JSON.stringify(s,null,2)));row.append(details);$("shots").append(row);
    }
    dirty=false;
  }
  $("versions").replaceChildren();
  for(const old of p.versions){
    const b=node("button","V"+old.number+(old.number===p.current?" · 当前":""),"secondary");
    b.onclick=()=>{$("comparison").textContent="V"+old.number+" / "+old.note+"\n"+old.film.shots.map(s=>s.id+" "+s.action).join("\n")+"\n\n当前 V"+p.current+"\n"+v.film.shots.map(s=>s.id+" "+s.action).join("\n")};$("versions").append(b);
    if(old.number!==p.current&&!shareMode){const r=node("button","回滚 V"+old.number,"secondary");r.disabled=running;r.onclick=()=>act("rollback",{version:old.number});$("versions").append(r)}
  }
  if(p.revision)$("comparison").textContent=JSON.stringify(p.revision,null,2);
  if(["FAILED","RECONCILIATION_REQUIRED"].includes(p.state))error(p.events.at(-1)?.detail||p.state);
}
async function refresh(){if(!project)return;try{render(await api("/projects/"+project.id))}catch(e){error(e)}}
function connect(){
  stream?.close();
  stream=new EventSource("/api/projects/"+project.id+"/events?token="+encodeURIComponent(token));
  stream.onmessage=e=>{const event=JSON.parse(e.data);if(event.seq>(project.events.at(-1)?.seq||0))refresh()};
  stream.onerror=()=>{if(project&&statusBusy.includes(project.state))refresh()};
}
async function act(action,body,method="POST"){
  if(busy||shareMode)return;
  busy=true;$("error").textContent="";
  try{dirty=false;render(await api("/projects/"+project.id+"/"+action,method,body),true)}catch(e){error(e)}finally{busy=false}
}
$("create").onsubmit=async e=>{
  e.preventDefault();if(busy||shareMode)return;
  const data=Object.fromEntries(new FormData(e.currentTarget));const access=data.access;delete data.access;
  data.app=app;data.duration=Number(data.duration);
  if(app==="homeecho"&&!["memory","landmark","dialect"].some(k=>data[k]?.trim())){error("至少填写一段记忆、一处地标或一句方言");return}
  busy=true;$("error").textContent="";const submit=e.currentTarget.querySelector("button");submit.disabled=true;
  try{const p=await api("/projects","POST",data,access);token=p.token;delete p.token;localStorage.setItem(storage,JSON.stringify({id:p.id,token}));dirty=false;render(p,true);connect();render(await api("/projects/"+p.id+"/plan","POST"),true)}
  catch(e){error(e)}finally{busy=false;submit.disabled=false}
};
$("restore").onclick=async()=>{try{const data=JSON.parse(localStorage.getItem(storage)||"null");if(!data)throw Error("没有本地项目");token=data.token;render(await api("/projects/"+data.id),true);connect()}catch(e){error(e)}};
$("save").onclick=()=>{
  const film=structuredClone(current().film);
  for(const row of $("shots").children){const s=film.shots.find(x=>x.id===row.dataset.id);row.querySelectorAll("textarea").forEach(t=>s[t.dataset.field]=t.value)}
  act("storyboard",{film},"PUT");
};
$("generate").onclick=async()=>{
  if(busy||shareMode)return;
  if(dirty){error("请先保存分镜修改");return}
  const v=current();if(!confirm("确认使用 "+v.plan.provider+" 生成影片？本次最多 "+v.plan.calls+" 次视频调用。"))return;
  busy=true;try{render(await api("/projects/"+project.id+"/approve","POST",{plan_hash:v.plan.hash,confirm:true}));render(await api("/projects/"+project.id+"/generate","POST"));connect()}catch(e){error(e)}finally{busy=false}
};
if($("revise"))$("revise").onclick=()=>{
  const ids=[...$("shots").children].filter(r=>r.querySelector("input").checked).map(r=>r.dataset.id);
  const note=$("note").value.trim();if(!ids.length||!note){error("请选择镜头并填写导演意见");return}if(dirty){error("请先保存分镜编辑");return}act("revise",{note,shot_ids:ids});
};
$("resume").onclick=async()=>{
  if(busy||!confirm("继续原批准计划？已知远端任务仅查询与下载，未提交分段仍可能消耗额度。"))return;
  await act("resume",{plan_hash:current().plan.hash,confirm:true});connect();
};
$("cancel").onclick=async()=>{
  if(!confirm("停止本地处理？已经提交的远端任务可能仍会运行和计费。"))return;
  try{const result=await api("/projects/"+project.id+"/cancel","POST");$("error").textContent=result.message}catch(e){error(e)}
};
if($("share"))$("share").onclick=async()=>{
  try{
    const result=await api("/projects/"+project.id+"/share","POST");
    const link=location.origin+"/homeecho#"+project.id+"."+result.token;
    try{await navigator.clipboard.writeText(link);$("error").textContent="已复制只读分享链接"}catch{prompt("复制本地分享链接",link)}
  }catch(e){error(e)}
};
async function init(){
  try{
    const health=await api("/health");$("mode").textContent=health.runtime+" / "+health.provider.name+(health.provider.mock?" · MOCK":" · 真实模式");
    $("access").hidden=health.runtime==="demo"&&health.provider.mock;
    for(const s of await api("/skills")){const d=node("details");d.append(node("summary",s.name+" / "+s.version),node("p",s.description),node("pre",s.body));$("skills").append(d)}
    if(app==="homeecho"&&location.hash){
      const [id,key]=location.hash.slice(1).split(".");shareMode=true;
      $("create").hidden=true;$("restore").hidden=true;$("share").hidden=true;
      document.querySelector(".behind").hidden=true;
      const shared=await api("/postcards/"+encodeURIComponent(id)+"?token="+encodeURIComponent(key));
      $("title").textContent=shared.title;$("state").textContent=shared.provider==="mock"?"MOCK":"POSTCARD";
      $("recipient").textContent="致 · "+(shared.recipient||"重要的人");
      $("message").textContent=shared.message;
      $("sender").textContent="— "+shared.sender+"\n"+shared.hometown;
      const url="/api/postcards/"+encodeURIComponent(id)+"/film?token="+encodeURIComponent(key);
      $("screen").querySelector(".empty").hidden=true;$("player").hidden=false;$("player").src=url;
      $("delivery").hidden=false;$("download").href=url+"&download=true";
    }
  }catch(e){error(e)}
}
init();
setInterval(()=>{if(project&&statusBusy.includes(project.state))refresh()},2500);
