"""Build a portable descent viewer from accepted native cockpit frames and timings."""
from __future__ import annotations

import argparse
from pathlib import Path
import json
import re

from PIL import Image
if __package__:
    from . import orbit_frame_cost as timing
else:
    import orbit_frame_cost as timing

NAMES = {"BasePass":"Surface shading", "LumenScreenProbeGather":"Lumen probes",
         "VolumetricCloud":"Volumetric clouds", "MainPass":"Main pass",
         "BatchedLights":"Batched lights", "PostPass":"Post pass",
         "NodeAndClusterCull":"Nanite culling", "Nanite::BasePass":"Nanite base pass"}


def proof(root, wave):
    if not re.fullmatch(r"[a-z0-9_]+",wave):
        raise ValueError(wave)
    work = root/wave
    metrics = json.loads((work/"orbit_timings.json").read_text())
    take = json.loads((work/"raider_orbital.json").read_text())
    log = work.with_suffix(".log").read_text(errors="replace")
    measured = timing.measure(take,log)
    for k,v in measured.items():
        if metrics.get(k)!=v:
            raise ValueError(f"Stale timing field {wave} {k}")
    if "VK_PRESENT_MODE_FIFO_KHR" not in log or "-FullScreen" not in log or "-RenderOffScreen" in log:
        raise ValueError("Expected the fullscreen playtest swapchain")
    if "-NoSound " in log or "Vulkan Async Compute has been DISABLED." not in log:
        raise ValueError("Unexpected sound or Vulkan queue configuration")
    if not measured["gear"]:
        raise ValueError("Need the separate landing gear telemetry")
    return metrics,take["samples"]


def shorten(k):
    if k.startswith("TemporalSuperResolution"):
        return "Temporal super resolution"
    return NAMES.get(k,k.split('(')[0])


def record(root,wave):
    stats,rows = proof(root,wave)
    if stats["screenshots"] or stats["movie_frames"]:
        raise ValueError("Use a timing-only run in the comparison")
    clips = [[round(v["wall_s"],4),round(v["wall_ms"],2),round(v["camera_agl_m"],1)] for v in rows]
    sections=[]
    gpu = {x["stage"]:x for x in stats["graphics"]}
    for row in stats["legs"]:
        sample = gpu.get(row["id"])
        section = dict(row)
        section["start"] = row["begin_s"]-stats["begin_s"]
        if sample:
            section["graphics"] = dict(total=sample["mean_ms"], frames=sample["frames"],
                passes=[[shorten(k),round(v,2)] for k,v in list(sample["exclusive_ms"].items())[:5]])
        sections.append(section)
    return dict(wave=wave, sections=sections, timeline=clips, **{k:stats[k] for k in
        ("fps","frames","seconds","p95_ms","p99_ms","max_ms","over_100","gear","lowest_m","worst")})


def build(root, take, runs):
    info,rows = proof(root,take)
    if info["screenshots"] != len(timing.GATES):
        raise ValueError("Need complete photo coverage")
    plates=[]
    for row in rows:
        if not row.get("image"):
            continue
        path=root/take/row["image"]
        with Image.open(path) as picture:
            if picture.size != (1920,1080) or picture.format!="PNG":
                raise ValueError(f"Expected a 1080p PNG at {path}")
            picture.verify()
        plates.append(dict(gate=row["gate_m"],src=path.relative_to(root).as_posix(),
                           height=row["camera_agl_m"],speed=row["speed_mps"],t=row["wall_s"]))
    if tuple(p["gate"] for p in plates)!=timing.GATES:
        raise ValueError("Missing gate")
    data=dict(plates=plates,photo=take,runs=[record(root,w) for w in runs])
    if not data["runs"]:
        raise ValueError("Missing independent timing run")
    template=Path(__file__).with_name("orbit_review.html").read_text()
    script=json.dumps(data,separators=(",",":"),allow_nan=False).replace("</","<\\/")
    assert template.count("@@DATA@@")==1
    page=root/"arden-orbit.html"
    tmp=page.with_suffix(".html.tmp")
    tmp.write_text(template.replace("@@DATA@@",script))
    tmp.replace(page)
    print(f"{page}   {len(plates)} views   {len(runs)} measured flights")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]/"Saved/Review")
    parser.add_argument("--take",required=True)
    parser.add_argument("--timings",nargs="+",required=True)
    args=parser.parse_args()
    build(args.root,args.take,args.timings)
