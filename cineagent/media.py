import json
import subprocess
from pathlib import Path

def run(args):
    subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180)

def dimensions(ratio):
    return {"16:9":(854,480),"9:16":(480,854),"1:1":(480,480)}[ratio]

def mock_clip(path,segment):
    w,h=dimensions(segment["ratio"])
    run(["ffmpeg","-y","-f","lavfi","-i",f"testsrc2=size={w}x{h}:rate=24",
         "-vf","drawtext=text=MOCK TEST PATTERN:fontcolor=white:fontsize=26:box=1:boxcolor=black:x=20:y=20",
         "-t",str(segment["duration"]),"-an","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(path)])

def probe(path):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=30))
    video=next((s for s in data["streams"] if s["codec_type"]=="video"),None)
    if not video: raise ValueError("No video stream")
    return {"duration":float(data["format"]["duration"]),"width":video["width"],"height":video["height"],"codec":video["codec_name"],"audio":any(s["codec_type"]=="audio" for s in data["streams"])}

def assemble(clips,out,ratio):
    w,h=dimensions(ratio)
    normalized=[]
    for i,path in enumerate(clips):
        target=out.parent/f"normalized-{i}.mp4"
        args=["ffmpeg","-y","-i",str(path)]
        if not probe(path)["audio"]:
            args+=["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
            audio="1:a:0"
        else: audio="0:a:0"
        args+=["-map","0:v:0","-map",audio,"-vf",f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=24,setsar=1",
               "-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2","-shortest",str(target)]
        run(args)
        normalized.append(target)
    manifest=out.parent/"concat.txt"
    manifest.write_text("\n".join("file '"+p.name+"'" for p in normalized))
    run(["ffmpeg","-y","-f","concat","-safe","1","-i",str(manifest),"-c","copy","-movflags","+faststart",str(out)])
    return probe(out)

def evaluate(path,duration,ratio):
    report=probe(path)
    issues=[]
    if abs(report["duration"]-duration)>0.5: issues.append("Duration outside 0.5s tolerance")
    if (report["width"],report["height"])!=dimensions(ratio): issues.append("Unexpected resolution")
    if report["codec"]!="h264": issues.append("Unexpected codec")
    return {"passed":not issues,"technical":report,"issues":issues,"sqs_total":None,
            "coverage":"FFprobe technical checks only","unverified":["visual quality","story","continuity","motion","sound quality"]}
