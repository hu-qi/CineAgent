import os
import asyncio
from pathlib import Path
from urllib.parse import urlparse
import httpx

class ReconciliationRequired(Exception): pass
class ProviderTaskFailed(Exception): pass

def capabilities(name):
    if name=="mock":
        return {"name":name,"model":"procedural-test-pattern","configured":True,"max_duration":30,"min_duration":15,"mock":True}
    if name=="xing":
        return {"name":name,"model":os.getenv("XING_VIDEO_MODEL","Xing-Video2.1"),"configured":bool(os.getenv("XING_VIDEO_API_KEY")),"max_duration":15,"min_duration":5,"mock":False}
    if name=="seedance":
        return {"name":name,"model":os.getenv("SEEDANCE_MODEL",""),"configured":bool(os.getenv("SEEDANCE_API_KEY") and os.getenv("SEEDANCE_MODEL")),"max_duration":30,"min_duration":4,"mock":False}
    raise ValueError("Unknown provider")

class VideoProvider:
    def __init__(self,name):
        self.name=name
        self.cap=capabilities(name)
        if not self.cap["configured"]: raise ValueError("Provider credentials/model missing")
        self.xing=name=="xing"
        if name=="mock": return
        prefix="XING_VIDEO" if self.xing else "SEEDANCE"
        self.base=os.getenv(prefix+"_BASE_URL","https://api-maas.teleai.com.cn" if self.xing else "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
        if urlparse(self.base).scheme!="https": raise ValueError("Provider requires HTTPS")
        self.headers={"Authorization":"Bearer "+os.environ[prefix+"_API_KEY"]}
        self.submit_path="/v1/services/aigc/video-generation/video-synthesis" if self.xing else "/contents/generations/tasks"
    def payload(self,s):
        if not self.cap["min_duration"]<=s["duration"]<=self.cap["max_duration"]: raise ValueError("Unsupported duration")
        if s["ratio"] not in ("16:9","9:16","1:1"): raise ValueError("Unsupported ratio")
        if self.xing:
            return {"model":self.cap["model"],"input":{"prompt":s["prompt"]},"parameters":{"duration":float(s["duration"]),"ratio":s["ratio"],"resolution":"480P","prompt_extend":False,"watermark":True}}
        return {"model":self.cap["model"],"content":[{"type":"text","text":s["prompt"]}],"duration":s["duration"],"ratio":s["ratio"],"resolution":"480p","watermark":True}
    async def submit(self,s):
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                r=await client.post(self.base+self.submit_path,json=self.payload(s),headers=self.headers)
                if r.status_code>=500: raise ReconciliationRequired("Provider submission response uncertain")
                if r.status_code>=400: raise ValueError(f"Provider rejected submission: HTTP {r.status_code}")
                data=r.json()
                job=(data.get("output") or {}).get("task_id") if self.xing else data.get("id")
                if not job:
                    if data.get("code")=="10903": raise ValueError("Xing rejected request")
                    raise ReconciliationRequired("Provider response has no task ID")
                return job
        except (httpx.TransportError, json_error()) as e:
            raise ReconciliationRequired("Submission uncertain; do not resubmit") from e
    async def poll(self,job,emit,cancelled):
        from urllib.parse import quote
        path=("/v1/tasks/" if self.xing else self.submit_path+"/")+quote(job,safe="")
        async with httpx.AsyncClient(timeout=30) as client:
            for _ in range(180):
                if cancelled(): raise asyncio.CancelledError()
                try:
                    r=await client.get(self.base+path,headers=self.headers)
                    if r.status_code in (429,500,502,503,504):
                        await asyncio.sleep(5); continue
                    r.raise_for_status()
                    data=r.json()
                except httpx.TransportError:
                    await asyncio.sleep(5); continue
                out=data.get("output",{}) if self.xing else data
                status=str(out.get("task_status") if self.xing else out.get("status")).lower()
                emit("generation.progress",status)
                if status=="succeeded":
                    url=out["video_url"] if self.xing else out["content"]["video_url"]
                    if self.xing:
                        if not url.startswith("/") or url.startswith("//"): raise ValueError("Unexpected Xing download path")
                        url="https://api-maas.teleai.com.cn/aipaas-file/lm"+url
                    return url
                if status in ("failed","cancelled","expired"):
                    raise ProviderTaskFailed("Provider task "+status)
                if status=="unknown":
                    raise ReconciliationRequired("Remote task status unknown")
                await asyncio.sleep(5)
        raise ReconciliationRequired("Polling timed out; known task retained")
    async def download(self,url,path:Path):
        parsed=urlparse(url)
        host=parsed.hostname or ""
        if parsed.scheme!="https" or parsed.username or parsed.password or not (host=="api-maas.teleai.com.cn" or host.endswith(".volces.com") or host.endswith(".volcengine.com")):
            raise ValueError("Unapproved media download host")
        tmp=path.with_suffix(".part")
        try:
            async with httpx.AsyncClient(timeout=120,follow_redirects=False) as client:
                async with client.stream("GET",url) as r:
                    r.raise_for_status()
                    size=0
                    with tmp.open("wb") as f:
                        async for chunk in r.aiter_bytes():
                            size+=len(chunk)
                            if size>200*1024*1024: raise ValueError("Media too large")
                            f.write(chunk)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)

def json_error():
    from json import JSONDecodeError
    return JSONDecodeError
