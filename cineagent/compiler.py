import hashlib
import json
from .contracts import CreativeRequest, FilmIR

COMPILER_VERSION = "1.0"

def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def compile_plan(request: CreativeRequest, film: FilmIR, provider: str, model: str):
    film.check_timeline(request.duration)
    if provider not in {"mock","xing","seedance"}:
        raise ValueError("Unsupported provider")
    # Xing accepts 5–15 s. Keep segments balanced; avoid an extra short call.
    durations = [request.duration] if provider != "xing" or request.duration <= 15 else [request.duration//2,request.duration-request.duration//2]
    segments = []
    start = 0
    for duration in durations:
        end = start+duration
        lines = [f"{film.title} | {film.style_bible} | {film.character_bible} | {film.scene_bible} | {film.continuity_bible}",
                 "No text overlays; maintain physically plausible motion and continuity."]
        for s in film.shots:
            if s.end <= start or s.start >= end:
                continue
            lines.append(f"{max(s.start,start)-start}–{min(s.end,end)-start}s: {s.scene}; {s.subject} {s.action}; {s.framing}, {s.camera}, {s.angle}, {s.lens}, {s.movement}; {s.composition}, {s.depth}, {s.layers}; {s.lighting}, {s.temperature}, {s.palette}; sound: {s.sound}; continuity: {s.continuity}; avoid: {s.negative}")
        prompt = "\n".join(lines)
        if provider == "xing" and len(prompt.encode("utf-8")) > 7500:
            raise ValueError("Xing prompt exceeds conservative size limit; shorten the storyboard")
        segment = {"index":len(segments),"duration":duration,"start":start,"prompt":prompt,"ratio":request.ratio,"resolution":"480p"}
        segment["hash"] = digest({"provider":provider,"model":model,**segment})
        segments.append(segment)
        start=end
    result={"compiler_version":COMPILER_VERSION,"provider":provider,"model":model,"segments":segments,"calls":len(segments),"cost":None}
    result["hash"]=digest(result)
    return result
