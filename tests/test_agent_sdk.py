"""Actual openJiuwen SDK invocation against a scripted, local OpenAI protocol fixture.

No paid LLM or video service is used. Tests the real framework, not AI creativity.
"""
import asyncio
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest
from cineagent.contracts import CreativeRequest
from cineagent.runtime import DemoRuntime, OpenJiuwenRuntime

@pytest.mark.skipif(os.getenv("RUN_SDK_SMOKE")!="1",reason="Requires installed optional openJiuwen SDK")
def test_sdk_native_skill_and_tool_loop(monkeypatch):
    import openjiuwen  # noqa: F401 — fail if the real SDK is not installed
    req=CreativeRequest(app="shotpilot",idea="纸鹤在书桌上随风摆动",duration=15)
    fixture=asyncio.run(DemoRuntime().plan(req,lambda *_:None))
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            tools=[t["function"]["name"] for t in data.get("tools",[]) if t.get("type")=="function"]
            calls.append(tools)
            idx=len(calls)
            message={"role":"assistant","content":"Done" if idx>=3 else None}
            finish="stop"
            if idx<=2:
                suffix="read_skill" if idx==1 else "submit_film"
                name=next((n for n in tools if suffix in n),None)
                if not name:
                    self.send_error(400,"Expected cinematic tool missing")
                    return
                args={"name":"storyboard-design"} if idx==1 else {"film_json":fixture.model_dump_json()}
                message["tool_calls"]=[{"id":"call_"+str(idx),"type":"function","function":{"name":name,"arguments":json.dumps(args,ensure_ascii=False)}}]
                finish="tool_calls"
            common={"id":"chatcmpl-fixture-"+str(idx),"created":0,"model":"gpt-4o-mini"}
            if data.get("stream"):
                self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.end_headers()
                delta=dict(message)
                if "tool_calls" in delta:
                    delta["tool_calls"]=[{"index":0,**delta["tool_calls"][0]}]
                chunks=[{"object":"chat.completion.chunk",**common,"choices":[{"index":0,"delta":delta,"finish_reason":None}]},
                        {"object":"chat.completion.chunk",**common,"choices":[{"index":0,"delta":{},"finish_reason":finish}]}]
                for chunk in chunks:
                    self.wfile.write(("data: "+json.dumps(chunk,ensure_ascii=False)+"\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")
            else:
                body=json.dumps({"object":"chat.completion",**common,"choices":[{"index":0,"message":message,"finish_reason":finish}],"usage":{"prompt_tokens":10,"completion_tokens":10,"total_tokens":20}},ensure_ascii=False).encode()
                self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try:
        monkeypatch.setenv("LLM_PROVIDER","OpenAI")
        monkeypatch.setenv("LLM_BASE_URL",f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("LLM_MODEL","gpt-4o-mini")
        monkeypatch.setenv("LLM_API_KEY","local-scripted-fixture-not-a-real-key")
        events=[]
        result=asyncio.run(asyncio.wait_for(OpenJiuwenRuntime().plan(req,lambda k,d:events.append((k,d))),timeout=60))
        assert result==fixture
        assert any(k=="skill.registry.loaded" for k,d in events)
        assert ("skill.completed","storyboard-design") in events
        assert ("tool.completed","Validated Film IR") in events
        assert len(calls)>=3
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=3)
