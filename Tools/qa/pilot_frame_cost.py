"""Measure the real Wyvern cockpit over the Arden approach.

Run after verify_take.py with a complete matching Insights graphics export.
Each FPS figure uses differences between game log frame numbers and the
wall clock. Clip sampling, duplicated movie frames and encoding do
not enter this calculation. Graphics figures use only complete frames well
inside each interval, on the same session initialization clock as AutoQA.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from math import isfinite
from pathlib import Path
import re
from statistics import median

if __package__:
    from . import gpu_frame_cost as gpu
else:
    import gpu_frame_cost as gpu

PHOTO = ('01_1000m.png','02_400m.png','03_100m.png','04_65m.png','05_grass.png','06_level.png')
NAMES = ('Entry to 1 km','1 km to 400 m','400 to 100 m','100 to 65 m',
         '65 m to the grass','Pull up','Level out')
EVENT = re.compile(r'^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]\[\s*(\d+)\].*?\[raider-air\]\s+\S+\s+ok (.+)$')
STAMP = "%Y.%m.%d-%H.%M.%S:%f"


def anchors(log):
    base=None
    records=[]
    for line in log.splitlines():
        start=gpu.STAMP.search(line)
        if start and start[3]:
            if base is not None:
                raise ValueError("Multiple launches")
            base=dt.datetime.strptime(start[1],STAMP)-dt.timedelta(seconds=float(start[3]))
        match=EVENT.match(line)
        if match:
            if base is None:
                raise ValueError("Missing launch clock")
            t=(dt.datetime.strptime(match[1],STAMP)-base).total_seconds()
            records.append((t,int(match[2]),match[3]))
    return records


def long_graphics_frames(rows):
    """Durations use the real graphics queue clock, including queue waits."""
    return [(start,end) for start,end,_ in gpu.complete_frames(rows,"GPU0-Graphics0")
            if end-start>=.25]


def post_actor_clock(rows, frames):
    """Unclamped frame intervals recorded independently of the movie."""
    if not any("wall_s" in s or "wall_ms" in s or "flight_tick" in s for s in rows):
        return None
    if len(rows)!=frames:
        raise ValueError("Partial wall clock")
    previous=0.
    steps=[]
    for index,s in enumerate(rows,1):
        current=s.get("wall_s",0.)
        step=s.get("wall_ms",0.)
        if not (s.get("flight_tick")==index and isfinite(current) and isfinite(step)
                and current>previous and step>0. and abs(step-1000.*(current-previous))<.01):
            raise ValueError("Non-consecutive wall samples")
        steps.append(step)
        previous=current
    ranked=sorted(steps)
    def near(p):
        return round(ranked[(p*frames+99)//100-1],3)
    return dict(source="post-actor wall clock",frames=frames,elapsed_s=round(previous,5),
                median_ms=round(median(steps),3),p95_ms=near(95),p99_ms=near(99),
                max_ms=near(100),over_50=sum(x>50 for x in steps),over_100=sum(x>100 for x in steps))


def flight(log, take, *, long_frames=()):
    if not take.get('ok') or not take.get('complete') or take.get('failure_count')!=0:
        raise ValueError("Game rejected take")
    if re.search(r'VK_ERROR_DEVICE_LOST|buffer overflow detected|fatal error:',log,re.I):
        raise ValueError("Incomplete graphics run")
    samples=take["samples"]
    photos=[s for s in samples if s.get("image")]
    if take["screenshots"]!=6 or tuple(s["image"] for s in photos)!=PHOTO:
        raise ValueError("Require six ordered camera gates")
    last=0.
    for s in samples:
        if not (last<s["time_s"]<48.5 and s["width"]==1920 and s["height"]==1080
                and 89.5<=s["fov_deg"]<=93.5 and s["camera_agl_m"]>20.):
            raise ValueError("Invalid post-camera sample")
        last=s["time_s"]
    records=anchors(log)
    def unique(key):
        matches=[r for r in records if key in r[2]]
        if len(matches)!=1:
            raise ValueError(f"Missing or duplicate gate {key}")
        return matches[0]
    begin=unique("Wyvern over Arden after")
    end=unique(" post-camera ticks, ")
    ticks=re.match(r'(\d+) post-camera ticks, 0 bad seats/HUD, 0 stale eyes .* 0 cuts',end[2])
    if not ticks:
        raise ValueError("Invalid seating or camera")
    frames=int(ticks[1])
    marks=[begin]
    offsets=[]
    for photo in photos:
        gate=unique(photo["image"]+" t ")
        match=re.search(r' t ([0-9.]+) eye ([0-9.]+) m,',gate[2])
        if (not match or abs(float(match[1])-photo["time_s"])>.0051
                or abs(float(match[2])-photo["camera_agl_m"])>.0051):
            raise ValueError(f'Mismatched still {photo["image"]}')
        offsets.append(gate[0]-photo["time_s"])
        marks.append(gate)
    marks.append(end)
    spread=max(offsets)-min(offsets)
    # At long hitches UE limits DeltaSeconds to .4 s. A camera clip that
    # advanced by .4 s can hide a multi-second pause. Accept the mismatch
    # only with the corresponding queue stalls and exact tick identities.
    capped=spread>.22 or abs(median(offsets)-begin[0])>.25 or abs(last-(end[0]-begin[0]))>.42
    if not 35.<=last:
        raise ValueError("Untrimmed flight required")
    clock=post_actor_clock(samples,frames)
    if clock:
        if any(abs(mark[0]-begin[0]-p["wall_s"])>.12 for mark,p in zip(marks[1:-1],photos)):
            raise ValueError("Flight and wall clock anchors diverged")
        tail=end[0]-begin[0]-clock["elapsed_s"]
        if not -.02<tail<.45:
            raise ValueError("Missing flight tail")
    if capped and not clock and (not long_frames or len(samples)!=frames):
        raise ValueError("Capture clock diverged from game log")
    counts=[0]+[i for i,s in enumerate(samples,1) if s.get("image")]+[len(samples)]
    measured=[0.]+[p["time_s"] for p in photos]+[last]
    segs=[]
    total=0
    for i,(a,b) in enumerate(zip(marks,marks[1:])):
        # The callback runs once per flight tick. The following tick logs
        # the summary instead of sampling the eye. Cross-check the wrap.
        n=(b[1]-a[1])%1000 - int(i==6)
        count=counts[i+1]-counts[i]
        if len(samples)==frames:
            if (n-count)%1000:
                raise ValueError("Gate tick count disagrees with log")
            n=count
        total+=n
        length=b[0]-a[0]
        sim=measured[i+1]-measured[i]
        stalls=[(s,e) for s,e in long_frames if a[0]<=.5*(s+e)<b[0]]
        if capped and not clock:
            # A timestamp clamp applies once per simulation step. Use
            # corroborating GPU measurements, never infer extra frame time
            # from the movie alone or count an async pass twice.
            limited=sum(abs(s.get("frame_ms",0.)-400.)<.01
                        for s in samples[counts[i]:counts[i+1]])
            evidence=[e-s-.4 for s,e in stalls if e-s>.4]
            if limited!=len(evidence) or abs(length-sim-sum(evidence))>.18:
                raise ValueError(f"Unverified wall clock difference in {NAMES[i]}")
        if not (n>=6 and .6<length<30. and 3.<n/length<180.):
            raise ValueError("Invalid time or frame count between gates")
        segs.append(dict(id=i+1,name=NAMES[i],frames=n,seconds=round(length,4),
                         fps=round(n/length,2),frame_ms=round(1000.*length/n,3),
                         begin_s=a[0],end_s=b[0],simulation_s=round(sim,5),
                         pauses_ms=[round((e-s)*1000,3) for s,e in stalls]))
    if total!=frames:
        raise ValueError(f"Gate counters disagree with post-camera ticks ({total} vs {frames})")
    elapsed=end[0]-begin[0]
    return dict(frames=frames,elapsed_s=round(elapsed,4),fps=round(frames/elapsed,2),
                simulation_s=round(last,4),clamped_and_verified=capped,post_actor=clock,
                mean_ms=round(1000.*elapsed/frames,3),clock_spread_ms=round(spread*1000,2),legs=segs)


def trace_cost(summary, rows):
    intervals=[]
    for v in summary['legs']:
        trim=max(.35,3*v["frame_ms"]*.001)
        if v["seconds"]<=2*trim+5*v["frame_ms"]*.001:
            continue
        intervals.append((v["begin_s"]+trim,v["end_s"]-trim,"log, trimmed",
                          dict(v,gpu_ms=None)))
    if not intervals:
        raise ValueError("No usable flight intervals")
    costs=gpu.analyze(rows,intervals)
    for row in costs:
        budget=1000*(row['end']-row['begin'])
        accounted=row['mean_ms']*row['frames']/budget
        if not isfinite(accounted) or not .65<accounted<1.001:
            raise ValueError("Insufficient matched graphics queue coverage")
    return costs


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--log",type=Path)
    cli.add_argument("--gpu",type=Path)
    cli.add_argument("--output",type=Path)
    args=cli.parse_args()
    take=json.loads((args.folder/"raider_meadow.json").read_text())
    log=(args.log or args.folder.with_suffix(".log")).read_text(errors="replace")
    pauses=long_graphics_frames(gpu.events(args.gpu)) if args.gpu else ()
    summary=flight(log,take,long_frames=pauses)
    if args.gpu:
        summary['graphics']=trace_cost(summary,gpu.events(args.gpu))
    if args.output:
        args.output.write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print(f'{summary["frames"]} flight ticks in {summary["elapsed_s"]} s, {summary["fps"]} FPS')
    if summary["post_actor"]:
        x=summary["post_actor"]
        print(f"Post-actor p95 {x['p95_ms']:.2f} ms, p99 {x['p99_ms']:.2f} ms, max {x['max_ms']:.2f} ms")
    if summary["clamped_and_verified"]:
        print(f'Game time capped at hitches. Simulated {summary["simulation_s"]} s. FPS includes the pauses.')
    costs={v["stage"]:v for v in summary.get("graphics",[])}
    for v in summary["legs"]:
        text=f'{v["name"]:19} {v["frames"]:4} ticks, {v["fps"]:5.2f} FPS'
        q=costs.get(v["id"])
        if q:
            text+=f', {q["frames"]} GPU frames, {q["mean_ms"]:.2f} ms | '+", ".join(
                f'{k} {x:.2f}' for k,x in list(q["exclusive_ms"].items())[:3])
        print(text)


if __name__=="__main__":
    main()

