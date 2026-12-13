import asyncio
import os
import secrets
import hmac
import hashlib
from pathlib import Path
from contextlib import asynccontextmanager
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Request, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from .contracts import CreativeRequest, FilmIR, Approval, EditRequest, RevisionRequest, Rollback
from .compiler import compile_plan
from .runtime import runtime, skills, OpenJiuwenRuntime
from .providers import capabilities, VideoProvider, ReconciliationRequired, ProviderTaskFailed
from .media import mock_clip, assemble, evaluate, probe
from .store import Store
import json

load_dotenv()
ROOT=Path(__file__).resolve().parents[1]
store=Store(os.getenv("DATA_DIR","./data"))
active=set()
cancel_requested=set()
MAX_CALLS=int(os.getenv("MAX_VIDEO_CALLS_PER_PROJECT","3"))
BUSY={"PLANNING","GENERATING","ASSEMBLING","EVALUATING"}
def secret_hash(value): return hashlib.sha256(value.encode()).hexdigest()
def public(p): return {k:v for k,v in p.items() if k not in {"owner_hash","share_hash"}}
def get(pid,key):
    p=store.get(pid)
    if not p or not key or not hmac.compare_digest(p["owner_hash"],secret_hash(key)):
        raise HTTPException(404,"Project not found")
    return p
def require_idle(p):
    if p["state"] in BUSY or p["id"] in active:
        raise HTTPException(409,"Project busy")
def request_of(p): return CreativeRequest.model_validate(p["request"])
def provider_name(): return os.getenv("VIDEO_PROVIDER","mock")
def event(p,kind,detail): store.event(p,kind,detail)
def fail(p,state,message):
    p["state"]=state
    event(p,"task.failed",message)
def real_mode(): return provider_name()!="mock" or os.getenv("AGENT_RUNTIME","demo")!="demo"
def require_real_entitlement(p):
    if real_mode() and not p.get("paid_authorized"):
        raise HTTPException(403,"Create an authorized project in real mode")
def set_version(p,film,note):
    require_real_entitlement(p)
    film.check_timeline(request_of(p).duration)
    cap=capabilities(provider_name())
    plan=compile_plan(request_of(p),film,cap["name"],cap["model"])
    p["versions"].append({"number":len(p["versions"])+1,"film":film.model_dump(),"plan":plan,"note":note,"artifact":None,"quality":None})
    p["current"]=len(p["versions"])
    p["state"]="AWAITING_APPROVAL"
    p["approved"]=None
    event(p,"review.required","Review storyboard and generation plan")
def version(p): return p["versions"][p["current"]-1]
def clean_error(e):
    # Avoid provider response bodies, secrets, paths and signed URLs in events.
    return str(e) if isinstance(e, (ValueError,ReconciliationRequired)) and not hasattr(e,"errors") else type(e).__name__

@asynccontextmanager
async def lifespan(app):
    for p in store.list():
        if p["state"] in BUSY:
            fail(p,"RECONCILIATION_REQUIRED" if p["state"]!="PLANNING" else "FAILED","Interrupted process; inspect task IDs before new generation")
    yield
app=FastAPI(title="CineAgent",version="0.1.0",lifespan=lifespan)
app.mount("/assets",StaticFiles(directory=ROOT/"web"),name="assets")
@app.get("/")
def index(): return FileResponse(ROOT/"web"/"index.html")
@app.get("/shotpilot")
def shotpilot(): return FileResponse(ROOT/"web"/"shotpilot.html")
@app.get("/homeecho")
def homeecho(): return FileResponse(ROOT/"web"/"homeecho.html")
@app.get("/api/health")
def health():
    return {"status":"ok","runtime":os.getenv("AGENT_RUNTIME","demo"),"provider":capabilities(provider_name())}
@app.get("/api/skills")
def list_skills(): return list(skills().values())
@app.get("/api/providers")
def providers(): return [capabilities(n) for n in ("mock","xing","seedance")]
@app.post("/api/projects")
def create(body:CreativeRequest,x_access_key:str=Header(default="")):
    if real_mode():
        key=os.getenv("APP_ACCESS_KEY","")
        if not key or not hmac.compare_digest(key,x_access_key): raise HTTPException(403,"Real mode requires local access key")
    token=secrets.token_urlsafe(32)
    p={"id":uuid4().hex,"owner_hash":secret_hash(token),"paid_authorized":real_mode(),"request":body.model_dump(),"state":"CREATED","versions":[],"current":0,"approved":None,"calls_used":0,"max_calls":MAX_CALLS,"events":[],"jobs":[]}
    event(p,"task.created",body.app)
    return {**public(p),"token":token}
@app.get("/api/projects/{pid}")
def project(pid:str,x_project_token:str=Header(default="")): return public(get(pid,x_project_token))
@app.post("/api/projects/{pid}/plan")
async def plan(pid:str,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p); require_real_entitlement(p)
        if p["state"]=="RECONCILIATION_REQUIRED": raise HTTPException(409,"Resolve uncertain submission first")
        p["state"]="PLANNING"; event(p,"planning.started","Planning "+p["request"]["app"])
    try:
        film=await asyncio.wait_for(runtime().plan(request_of(p),lambda k,d:event(p,k,d)),timeout=180)
        set_version(p,film,"Initial planning")
    except Exception as e:
        fail(p,"FAILED",type(e).__name__)
    return public(p)
@app.put("/api/projects/{pid}/storyboard")
def edit(pid:str,body:EditRequest,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p)
        if p["state"]=="RECONCILIATION_REQUIRED": raise HTTPException(409,"Resolve uncertain submission first")
        try: set_version(p,body.film,"Manual storyboard edit")
        except ValueError as e: raise HTTPException(422,str(e))
        return public(p)
@app.post("/api/projects/{pid}/revise")
async def revise(pid:str,body:RevisionRequest,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p); require_real_entitlement(p)
        if not p["current"] or p["state"]=="RECONCILIATION_REQUIRED": raise HTTPException(409,"No editable version")
        film=FilmIR.model_validate(version(p)["film"])
        if not set(body.shot_ids)<={s.id for s in film.shots}: raise HTTPException(422,"Unknown shot")
        p["state"]="PLANNING"; event(p,"revision.started",",".join(body.shot_ids))
    try:
        agent=runtime()
        if isinstance(agent,OpenJiuwenRuntime):
            film=await asyncio.wait_for(agent.plan(request_of(p),lambda k,d:event(p,k,d),previous=film,revision=body),timeout=180)
        else:
            for shot in film.shots:
                if shot.id in body.shot_ids: shot.action+="；导演修改要求："+body.note
        set_version(p,film,body.note)
        p["revision"]={"affected":body.shot_ids,"note":body.note,"warning":"Only selected storyboard fields changed; full affected segments may change visually."}
        event(p,"revision.created",",".join(body.shot_ids))
    except Exception as e:
        fail(p,"FAILED",type(e).__name__)
    return public(p)
@app.post("/api/projects/{pid}/rollback")
def rollback(pid:str,body:Rollback,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p)
        if p["state"]=="RECONCILIATION_REQUIRED": raise HTTPException(409,"Resolve uncertain submission first")
        if body.version>len(p["versions"]): raise HTTPException(404,"Version not found")
        p["current"]=body.version; p["approved"]=None
        p["state"]="COMPLETED" if version(p)["artifact"] else "AWAITING_APPROVAL"
        event(p,"version.selected",str(body.version))
        return public(p)
def cached(p,s):
    for job in p["jobs"]:
        if job["hash"]==s["hash"] and job["state"]=="COMPLETED" and Path(job["file"]).is_file():
            return Path(job["file"])
def pending(p,s):
    return next((j for j in reversed(p["jobs"]) if j["hash"]==s["hash"] and j["state"] in {"SUBMITTING","GENERATING"}),None)
def needed(p):
    return sum(cached(p,s) is None and pending(p,s) is None for s in version(p)["plan"]["segments"])
def check_generation(p):
    plan=version(p)["plan"]
    cap=capabilities(plan["provider"])
    if plan["provider"]!="mock" and not p.get("paid_authorized"): raise HTTPException(403,"Paid project not authorized")
    if not cap["configured"] or cap["model"]!=plan["model"]: raise HTTPException(409,"Provider configuration missing or changed")
    if needed(p)+p["calls_used"]>p["max_calls"]: raise HTTPException(409,"Budget exhausted")
    return plan
@app.post("/api/projects/{pid}/approve")
def approve(pid:str,body:Approval,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p)
        if p["state"] not in {"AWAITING_APPROVAL","APPROVED"} or version(p)["plan"]["hash"]!=body.plan_hash: raise HTTPException(409,"Plan changed or not reviewable")
        if needed(p)+p["calls_used"]>p["max_calls"]: raise HTTPException(409,"Budget exhausted")
        p["approved"]=body.plan_hash; p["state"]="APPROVED"; event(p,"generation.approved",body.plan_hash)
        return public(p)
async def generate_worker(pid):
    p=store.get(pid); v=version(p); plan=v["plan"]
    directory=store.root/pid/str(v["number"]); directory.mkdir(parents=True,exist_ok=True)
    try:
        provider=VideoProvider(plan["provider"])
        clips=[]
        for s in plan["segments"]:
            old=cached(p,s)
            if old:
                clips.append(old); event(p,"artifact.reused",s["hash"]); continue
            if pid in cancel_requested: raise asyncio.CancelledError()
            job=pending(p,s)
            if job:
                if not job["remote_id"]:
                    if plan["provider"]!="mock": raise ReconciliationRequired("Unknown submission ID; no automatic retry")
                    job["state"]="FAILED"; event(p,"mock.interrupted","Discard incomplete local test segment")
                    job=None
                else:
                    event(p,"generation.resumed",job["remote_id"])
            if not job:
                if p["calls_used"]>=p["max_calls"]: raise ValueError("Budget exhausted")
                path=directory/f"segment-{s['index']}.mp4"
                job={"hash":s["hash"],"state":"SUBMITTING","remote_id":None,"file":str(path)}
                p["jobs"].append(job); p["calls_used"]+=1
                event(p,"tool.called","video provider "+plan["provider"])
                if plan["provider"]!="mock":
                    try:
                        job["remote_id"]=await provider.submit(s)
                    except ValueError:
                        job["state"]="FAILED"; event(p,"generation.rejected","Provider rejected request"); raise
                    job["state"]="GENERATING"; event(p,"generation.submitted",job["remote_id"])
            path=Path(job["file"])
            if plan["provider"]=="mock":
                try: await asyncio.to_thread(mock_clip,path,s)
                except Exception:
                    job["state"]="FAILED"; raise
                event(p,"generation.completed","MOCK test pattern")
            else:
                try:
                    url=await provider.poll(job["remote_id"],lambda k,d:event(p,k,d),lambda:pid in cancel_requested)
                    await provider.download(url,path)
                    probe(path)
                except ProviderTaskFailed:
                    job["state"]="FAILED"; event(p,"generation.failed","Remote task terminal failure"); raise
                except ReconciliationRequired: raise
                except Exception as e:
                    raise ReconciliationRequired("Remote task retained; resume polling/download") from e
            probe(path)
            job["state"]="COMPLETED"; clips.append(path); event(p,"artifact.created",path.name)
        if pid in cancel_requested: raise asyncio.CancelledError()
        p["state"]="ASSEMBLING"; event(p,"tool.called","FFmpeg assemble")
        out=directory/"film.mp4"
        await asyncio.to_thread(assemble,clips,out,p["request"]["ratio"])
        p["state"]="EVALUATING"; event(p,"tool.completed","FFmpeg assemble")
        v["quality"]=await asyncio.to_thread(evaluate,out,p["request"]["duration"],p["request"]["ratio"])
        if not v["quality"]["passed"]: raise ValueError("Technical media quality gate failed")
        if pid in cancel_requested: raise asyncio.CancelledError()
        v["artifact"]=str(out)
        p["state"]="COMPLETED"; event(p,"evaluation.completed","Technical checks passed; visual SQS unverified")
    except asyncio.CancelledError:
        uncertain=plan["provider"]!="mock" and any(j["state"] in {"SUBMITTING","GENERATING"} for j in p["jobs"])
        p["state"]="RECONCILIATION_REQUIRED" if uncertain else "CANCELLED"
        event(p,"task.cancelled","Local cancellation; any submitted remote task may continue")
    except ReconciliationRequired as e:
        fail(p,"RECONCILIATION_REQUIRED",str(e))
    except Exception as e:
        fail(p,"FAILED",type(e).__name__)
    finally:
        active.discard(pid); cancel_requested.discard(pid)
@app.post("/api/projects/{pid}/generate")
async def generate(pid:str,background:BackgroundTasks,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token)
        if p["state"] in BUSY or p["state"]=="COMPLETED": return public(p)
        if p["state"]!="APPROVED" or p["approved"]!=version(p)["plan"]["hash"]: raise HTTPException(409,"Explicit approval required")
        plan=check_generation(p)
        if any(j["state"] in {"SUBMITTING","GENERATING"} for j in p["jobs"]): raise HTTPException(409,"Reconciliation required")
        p["state"]="GENERATING"; active.add(pid); event(p,"generation.started",plan["provider"])
        background.add_task(generate_worker,pid)
        return public(p)
@app.post("/api/projects/{pid}/resume")
async def resume(pid:str,body:Approval,background:BackgroundTasks,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p)
        if p["state"] not in {"RECONCILIATION_REQUIRED","CANCELLED"} or not p["current"] or p["approved"]!=body.plan_hash or version(p)["plan"]["hash"]!=body.plan_hash:
            raise HTTPException(409,"Original approved plan required")
        plan=check_generation(p)
        if plan["provider"]!="mock" and any(j["state"]=="SUBMITTING" and not j["remote_id"] for j in p["jobs"]):
            raise HTTPException(409,"Uncertain submission without task ID; verify in provider console")
        if plan["provider"]=="mock":
            for j in p["jobs"]:
                if j["state"] in {"SUBMITTING","GENERATING"}: j["state"]="FAILED"
            if needed(p)+p["calls_used"]>p["max_calls"]: raise HTTPException(409,"Budget exhausted")
        p["state"]="GENERATING"; active.add(pid); event(p,"generation.resume.requested",plan["provider"])
        background.add_task(generate_worker,pid)
        return public(p)
@app.post("/api/projects/{pid}/cancel")
async def cancel(pid:str,x_project_token:str=Header(default="")):
    p=get(pid,x_project_token)
    if pid not in active: raise HTTPException(409,"No active generation")
    cancel_requested.add(pid)
    return {"accepted":True,"message":"Stop local processing; submitted provider task may continue"}
@app.post("/api/projects/{pid}/share")
def share(pid:str,x_project_token:str=Header(default="")):
    with store.lock:
        p=get(pid,x_project_token); require_idle(p)
        if p["request"]["app"]!="homeecho" or not p["current"] or not version(p)["artifact"]:
            raise HTTPException(409,"Completed postcard required")
        token=secrets.token_urlsafe(32)
        p["share_hash"]=secret_hash(token); p["share_version"]=p["current"]
        event(p,"postcard.shared","Read-only share capability issued")
        return {"token":token}
def get_shared(pid,token):
    p=store.get(pid)
    if not p or not token or not hmac.compare_digest(p.get("share_hash",""),secret_hash(token)):
        raise HTTPException(404,"Postcard not found")
    v=p["versions"][p["share_version"]-1]
    if not v["artifact"]: raise HTTPException(404)
    return p,v
@app.get("/api/postcards/{pid}")
def postcard(pid:str,token:str):
    p,v=get_shared(pid,token)
    return {"id":pid,"title":v["film"]["title"],"hometown":p["request"]["hometown"],"recipient":p["request"]["recipient"],"message":p["request"]["message"],"sender":p["request"]["sender"],"provider":v["plan"]["provider"]}
@app.get("/api/postcards/{pid}/film")
def postcard_film(pid:str,token:str,download:bool=False):
    p,v=get_shared(pid,token)
    if not Path(v["artifact"]).is_file(): raise HTTPException(404)
    return FileResponse(v["artifact"],media_type="video/mp4",filename="homeecho.mp4" if download else None)
@app.get("/api/projects/{pid}/events")
async def events(pid:str,request:Request,token:str):
    get(pid,token)
    async def stream():
        cursor=0
        while not await request.is_disconnected():
            p=get(pid,token)
            for e in p["events"][cursor:]:
                yield "data: "+json.dumps(e,ensure_ascii=False)+"\n\n"
            cursor=len(p["events"])
            yield ": heartbeat\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache"})
@app.get("/api/projects/{pid}/film")
def film(pid:str,token:str,download:bool=False,v:int|None=None):
    p=get(pid,token); i=(v or p["current"])-1
    if i<0 or i>=len(p["versions"]): raise HTTPException(404)
    path=p["versions"][i]["artifact"]
    if not path or not Path(path).is_file(): raise HTTPException(404,"Film unavailable")
    return FileResponse(path,media_type="video/mp4",filename="cineagent.mp4" if download else None)
