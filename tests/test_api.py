from fastapi.testclient import TestClient
from cineagent import api
from cineagent.store import Store

def test_two_products(tmp_path,monkeypatch):
    monkeypatch.setattr(api,"store",Store(tmp_path))
    monkeypatch.setenv("AGENT_RUNTIME","demo")
    monkeypatch.setenv("VIDEO_PROVIDER","mock")
    with TestClient(api.app) as client:
        for app in ("shotpilot","homeecho"):
            assert client.get("/"+app).status_code==200
            data=client.post("/api/projects",json={"app":app,"idea":"museum","memory":"海边","duration":15}).json()
            pid=data["id"]; headers={"X-Project-Token":data["token"]}
            base="/api/projects/"+pid
            assert client.get(base).status_code==404
            assert client.post(base+"/generate",headers=headers).status_code==409
            planned=client.post(base+"/plan",headers=headers).json()
            assert planned["state"]=="AWAITING_APPROVAL", planned
            plan=planned["versions"][0]["plan"]
            assert client.post(base+"/approve",headers=headers,json={"plan_hash":"bad","confirm":True}).status_code==409
            assert client.post(base+"/approve",headers=headers,json={"plan_hash":plan["hash"],"confirm":True}).status_code==200
            assert client.post(base+"/generate",headers=headers).status_code==200
            complete=client.get(base,headers=headers).json()
            assert complete["state"]=="COMPLETED",complete
            assert complete["calls_used"]==1
            assert client.post(base+"/generate",headers=headers).status_code==200
            assert client.get(base,headers=headers).json()["calls_used"]==1
            assert client.get(base+"/film",params={"token":data["token"]}).status_code==200
            revised=client.post(base+"/revise",headers=headers,json={"note":"lower camera","shot_ids":["S02"]}).json()
            assert len(revised["versions"])==2
            assert revised["versions"][0]["film"]["shots"][0]==revised["versions"][1]["film"]["shots"][0]
            assert client.post(base+"/rollback",headers=headers,json={"version":1}).json()["state"]=="COMPLETED"

def test_read_only_share(tmp_path,monkeypatch):
    monkeypatch.setattr(api,"store",Store(tmp_path))
    monkeypatch.setenv("AGENT_RUNTIME","demo")
    monkeypatch.setenv("VIDEO_PROVIDER","mock")
    with TestClient(api.app) as client:
        data=client.post("/api/projects",json={"app":"homeecho","memory":"海边","message":"记得海风","recipient":"妈妈","duration":15}).json()
        base="/api/projects/"+data["id"]; headers={"X-Project-Token":data["token"]}
        plan=client.post(base+"/plan",headers=headers).json()["versions"][0]["plan"]
        client.post(base+"/approve",headers=headers,json={"plan_hash":plan["hash"],"confirm":True})
        client.post(base+"/generate",headers=headers)
        share=client.post(base+"/share",headers=headers).json()["token"]
        url="/api/postcards/"+data["id"]
        assert client.get(url,params={"token":share}).json()["message"]=="记得海风"
        assert client.get(url+"/film",params={"token":share}).status_code==200
        assert client.get(base,headers={"X-Project-Token":share}).status_code==404
        assert client.get(url,params={"token":data["token"]}).status_code==404
        client.post(base+"/share",headers=headers)
        assert client.get(url,params={"token":share}).status_code==404

def test_resume_known_task(tmp_path,monkeypatch):
    from cineagent.providers import ReconciliationRequired
    from cineagent.media import mock_clip
    monkeypatch.setattr(api,"store",Store(tmp_path))
    monkeypatch.setenv("AGENT_RUNTIME","demo")
    monkeypatch.setenv("VIDEO_PROVIDER","xing")
    monkeypatch.setenv("XING_VIDEO_API_KEY","fake-test-key")
    monkeypatch.setenv("APP_ACCESS_KEY","local-test-only")
    calls={"submit":0,"poll":0}
    class FakeProvider:
        def __init__(self,name): pass
        async def submit(self,segment):
            calls["submit"]+=1
            return "known-test-id"
        async def poll(self,job,emit,cancelled):
            calls["poll"]+=1
            if calls["poll"]==1: raise ReconciliationRequired("test interruption")
            return "test"
        async def download(self,url,path):
            mock_clip(path,{"ratio":"16:9","duration":15})
    monkeypatch.setattr(api,"VideoProvider",FakeProvider)
    with TestClient(api.app) as client:
        body={"app":"shotpilot","idea":"museum","duration":15}
        assert client.post("/api/projects",json=body).status_code==403
        data=client.post("/api/projects",json=body,headers={"X-Access-Key":"local-test-only"}).json()
        base="/api/projects/"+data["id"]; headers={"X-Project-Token":data["token"]}
        plan=client.post(base+"/plan",headers=headers).json()["versions"][0]["plan"]
        approval={"plan_hash":plan["hash"],"confirm":True}
        client.post(base+"/approve",headers=headers,json=approval)
        client.post(base+"/generate",headers=headers)
        assert client.get(base,headers=headers).json()["state"]=="RECONCILIATION_REQUIRED"
        assert client.post(base+"/resume",headers=headers,json=approval).status_code==200
        result=client.get(base,headers=headers).json()
        assert result["state"]=="COMPLETED",result
        assert result["calls_used"]==1 and calls["submit"]==1
