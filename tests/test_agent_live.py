import os
import asyncio
import pytest
from cineagent.runtime import OpenJiuwenRuntime
from cineagent.contracts import CreativeRequest

@pytest.mark.skipif(os.getenv("RUN_LIVE_AGENT")!="1",reason="Requires explicit LLM credentials and consent")
def test_live_react_tools():
    events=[]
    req=CreativeRequest(app="shotpilot",idea="一只纸鹤在书桌上随风轻轻摆动",duration=15)
    film=asyncio.run(OpenJiuwenRuntime().plan(req,lambda k,d:events.append((k,d))))
    assert film.check_timeline(15)
    assert any(k=="skill.completed" for k,d in events)
    assert any(k=="tool.completed" for k,d in events)
