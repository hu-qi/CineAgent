import asyncio
import pytest
from cineagent.contracts import CreativeRequest, FilmIR
from cineagent.runtime import DemoRuntime,skills
from cineagent.compiler import compile_plan
from cineagent.providers import VideoProvider
from cineagent.media import mock_clip, assemble, evaluate

def get_film(request):
    return asyncio.run(DemoRuntime().plan(request,lambda *_:None))

@pytest.mark.parametrize("duration",[15,20,25,30])
def test_timeline_and_xing(duration):
    req=CreativeRequest(app="shotpilot",idea="夜间博物馆",duration=duration)
    f=get_film(req)
    assert f.check_timeline(duration)
    plan=compile_plan(req,f,"xing","Xing-Video2.1")
    assert sum(s["duration"] for s in plan["segments"])==duration
    assert all(5<=s["duration"]<=15 for s in plan["segments"])
    assert plan["hash"]==compile_plan(req,f,"xing","Xing-Video2.1")["hash"]
    f.shots[0].end+=1
    with pytest.raises(ValueError): f.check_timeline(duration)

def test_memory_and_skills():
    with pytest.raises(ValueError): CreativeRequest(app="homeecho")
    req=CreativeRequest(app="homeecho",memory="海边放学",recipient="妈妈")
    assert "海边" in get_film(req).scene_bible
    assert "echo-narrative" in skills()

def test_provider_payload(monkeypatch):
    monkeypatch.setenv("XING_VIDEO_API_KEY","not-a-real-key")
    req=CreativeRequest(app="shotpilot",idea="museum",duration=20)
    p=compile_plan(req,get_film(req),"xing","Xing-Video2.1")
    data=VideoProvider("xing").payload(p["segments"][0])
    assert data["model"]=="Xing-Video2.1"
    assert data["parameters"]["duration"]==10.0

def test_media(tmp_path):
    path=tmp_path/"clip.mp4"
    mock_clip(path,{"ratio":"1:1","duration":2})
    out=tmp_path/"film.mp4"
    assemble([path],out,"1:1")
    result=evaluate(out,2,"1:1")
    assert result["passed"]
    assert result["sqs_total"] is None
