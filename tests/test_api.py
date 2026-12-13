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
